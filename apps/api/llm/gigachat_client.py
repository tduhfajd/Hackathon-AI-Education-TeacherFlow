"""GigaChat LLM client — production hot-path + CI cross-check (plan D10).

OAuth2 flow:
  1. POST {GIGACHAT_OAUTH_URL} with Basic auth (`GIGACHAT_AUTH_KEY` is
     base64(client_id:client_secret), exactly the string Sber gives in
     Personal Cabinet). Body: `scope=GIGACHAT_API_B2B`. Headers must
     include a fresh `RqUID` (uuid4).
  2. Response: `{access_token, expires_at}` — `expires_at` is unix-ms.
  3. Cache the token until 30s before expiry; refresh on miss.

Chat:
  POST {GIGACHAT_API_URL}/chat/completions with Bearer token (OpenAI-compatible shape).

Concurrency + budget (plan §1.2 / CLAUDE.md contract 5):
  Global `asyncio.Semaphore(8)` belongs in the pipeline layer (which
  owns the event loop). This client is **synchronous** for Day 1 — it's
  called from scripts and tests, not from the pipeline yet. When the
  pipeline lands (Day 2+), it wraps `client.call(...)` in
  `async with semaphore: await asyncio.to_thread(client.call, ...)` or
  switches to an async client. The semaphore is the pipeline's
  responsibility, not the client's.

Async toggle (`GIGACHAT_ASYNC=1`):
  Sber's "async" pricing is half the "sync" rate — same wire protocol,
  different SLA. For Day 1 we record the flag in the request payload
  (`x-async`) but otherwise behave identically. Per .env.example the
  default is `0` (sync, hot-path); CI sets `1` (async, batch).

Day 1 PR #4 ships OAuth + chat plumbing. Real prompts arrive Day 2;
until then `call()` raises `LLMError` with a "prompt file missing" pointer.
"""

from __future__ import annotations

import json
import logging
import os
import threading
import time
import uuid
from pathlib import Path
from typing import Any, TypeVar

logger = logging.getLogger(__name__)

_REPO_ROOT = Path(__file__).resolve().parents[3]
_SYSTEM_CA_BUNDLE = Path("/etc/ssl/certs/ca-certificates.crt")

import httpx
from pydantic import BaseModel, ValidationError

from apps.api.config import get_settings
from apps.api.llm.base import LLMError, render_messages
from apps.api.llm.metrics import record_llm_call, record_llm_tokens
from apps.api.llm.json_utils import (
    close_truncated_json_object,
    extract_json_object,
    normalize_json_like,
    salvage_variants_array_json,
    salvage_verdicts_array_json,
)

T = TypeVar("T", bound=BaseModel)


def _parse_chat_json(content: str) -> dict[str, Any]:
    """Parse LLM JSON with fence stripping, truncation repair, and variant salvage."""
    extracted = extract_json_object(content)
    scrubbed = normalize_json_like(extracted)

    try:
        return json.loads(scrubbed)
    except json.JSONDecodeError:
        pass

    for candidate in (
        normalize_json_like(close_truncated_json_object(extracted)),
        normalize_json_like(close_truncated_json_object(content)),
        extracted,
    ):
        try:
            return json.loads(candidate)
        except json.JSONDecodeError:
            continue

    for salvage_fn in (salvage_variants_array_json, salvage_verdicts_array_json):
        salvaged = salvage_fn(content)
        if salvaged is not None:
            return salvaged

    raise LLMError(f"GigaChat content is not valid JSON: {content[:500]}") from None


class _CachedToken:
    __slots__ = ("token", "expires_at_s")

    def __init__(self, token: str, expires_at_s: float) -> None:
        self.token = token
        self.expires_at_s = expires_at_s

    def is_fresh(self, *, skew_s: float = 30.0) -> bool:
        return time.time() + skew_s < self.expires_at_s


_TOKEN_CACHE: dict[tuple[str, str, str], _CachedToken] = {}
_TOKEN_CACHE_LOCK = threading.Lock()
_CHAT_THROTTLE_LOCK = threading.Lock()
_NEXT_CHAT_REQUEST_AT = 0.0


def clear_token_cache() -> None:
    """Clear the process-wide OAuth cache; useful for tests and 401 recovery."""
    with _TOKEN_CACHE_LOCK:
        _TOKEN_CACHE.clear()


def _reserve_chat_slot(min_interval_s: float) -> None:
    """Space chat requests across worker threads to avoid provider 429s."""
    if min_interval_s <= 0:
        return
    global _NEXT_CHAT_REQUEST_AT
    with _CHAT_THROTTLE_LOCK:
        now = time.monotonic()
        wait_s = max(0.0, _NEXT_CHAT_REQUEST_AT - now)
        _NEXT_CHAT_REQUEST_AT = max(now, _NEXT_CHAT_REQUEST_AT) + min_interval_s
    if wait_s > 0:
        time.sleep(wait_s)


def _resolve_ssl_verify(raw: str) -> bool | str:
    """Map GIGACHAT_CA_BUNDLE to a path httpx can load.

    Local dev often uses ``./infra/certs/...`` relative to the repo root.
    Production images install the Russian CA into the system store instead
    of copying ``infra/certs`` under ``/app``.
    """
    value = raw.strip()
    if not value:
        return True
    path = Path(value)
    if not path.is_absolute():
        path = _REPO_ROOT / path
    if path.is_file():
        return str(path)
    if _SYSTEM_CA_BUNDLE.is_file():
        logger.warning(
            "GIGACHAT_CA_BUNDLE %r not found; falling back to %s",
            raw,
            _SYSTEM_CA_BUNDLE,
        )
        return str(_SYSTEM_CA_BUNDLE)
    logger.warning("GIGACHAT_CA_BUNDLE %r not found; using default SSL verify", raw)
    return True


def _usage_tokens(body: dict[str, Any]) -> int:
    """OpenAI-compatible usage block from GigaChat chat/completions."""
    usage = body.get("usage")
    if not isinstance(usage, dict):
        return 0
    total = usage.get("total_tokens")
    if isinstance(total, int) and total > 0:
        return total
    prompt = usage.get("prompt_tokens") or 0
    completion = usage.get("completion_tokens") or 0
    try:
        return max(0, int(prompt) + int(completion))
    except (TypeError, ValueError):
        return 0


def _retry_after_seconds(resp: httpx.Response, attempt: int) -> float:
    raw = resp.headers.get("retry-after")
    if raw:
        try:
            return max(1.0, min(60.0, float(raw)))
        except ValueError:
            pass
    return min(30.0, 4.0 * (attempt + 1))


class GigaChatClient:
    def __init__(
        self,
        *,
        auth_key: str | None = None,
        scope: str | None = None,
        oauth_url: str | None = None,
        api_url: str | None = None,
        model: str | None = None,
        async_mode: bool | None = None,
        ca_bundle: str | None = None,
        timeout_s: float | None = None,
    ) -> None:
        settings = get_settings()
        self.auth_key = auth_key or os.environ.get("GIGACHAT_AUTH_KEY", "")
        self.scope = scope or os.environ.get("GIGACHAT_SCOPE", "GIGACHAT_API_B2B")
        self.oauth_url = (oauth_url or os.environ.get(
            "GIGACHAT_OAUTH_URL",
            "https://ngw.devices.sberbank.ru:9443/api/v2/oauth",
        )).rstrip("/")
        self.api_url = (api_url or os.environ.get(
            "GIGACHAT_API_URL",
            "https://gigachat.devices.sberbank.ru/api/v1",
        )).rstrip("/")
        self.model = model or os.environ.get("GIGACHAT_MODEL_PRO", "GigaChat-2-Pro")
        if async_mode is None:
            async_mode = os.environ.get("GIGACHAT_ASYNC", "0") == "1"
        self.async_mode = async_mode
        if ca_bundle is not None and not isinstance(ca_bundle, str):
            self.ca_bundle = ca_bundle
        else:
            raw_ca = ca_bundle if isinstance(ca_bundle, str) else os.environ.get("GIGACHAT_CA_BUNDLE", "")
            self.ca_bundle = _resolve_ssl_verify(raw_ca)
        self.timeout_s = timeout_s if timeout_s is not None else settings.gigachat_timeout_s
        self.max_retries = max(0, settings.gigachat_max_retries)
        self.min_interval_s = max(0.0, settings.gigachat_min_interval_s)
        self._token: _CachedToken | None = None

        if not self.auth_key:
            raise LLMError(
                "GIGACHAT_AUTH_KEY is not set — refusing to construct GigaChatClient. "
                "Use LLM_BACKEND=fake|recorded for offline runs."
            )

    def call(
        self,
        *,
        prompt: str,
        fixture_id: str,
        schema: type[T],
        request_id: str | None = None,
        variables: dict[str, str] | None = None,
        max_tokens: int | None = None,
    ) -> T:
        messages = render_messages(prompt=prompt, fixture_id=fixture_id, variables=variables)
        record_llm_call(1)
        raw = self._post_chat(
            messages=messages,
            request_id=request_id,
            max_tokens=max_tokens,
        )
        try:
            return schema.model_validate(raw)
        except ValidationError as first_err:
            from apps.api.observability.subject_metrics import record_json_validation_failure

            record_json_validation_failure(prompt=prompt, request_id=request_id)
            record_llm_call(1)
            retry_messages = messages + [
                {"role": "assistant", "content": json.dumps(raw, ensure_ascii=False)},
                {
                    "role": "user",
                    "content": (
                        "Your previous response failed schema validation: "
                        f"{first_err}. Respond again with strictly valid JSON only."
                    ),
                },
            ]
            raw_retry = self._post_chat(
                messages=retry_messages,
                request_id=request_id,
                max_tokens=max_tokens,
            )
            try:
                return schema.model_validate(raw_retry)
            except ValidationError as second_err:
                record_json_validation_failure(prompt=prompt, request_id=request_id)
                raise LLMError(
                    f"GigaChat response failed schema validation after 1 retry "
                    f"for {schema.__name__}: {second_err}"
                ) from second_err

    def _http_client(self) -> httpx.Client:
        verify: bool | str = self.ca_bundle if isinstance(self.ca_bundle, str) else True
        return httpx.Client(timeout=self.timeout_s, verify=verify)

    def _get_token(self) -> str:
        if self._token and self._token.is_fresh():
            return self._token.token

        cache_key = (self.oauth_url, self.scope, self.auth_key)
        with _TOKEN_CACHE_LOCK:
            cached = _TOKEN_CACHE.get(cache_key)
            if cached and cached.is_fresh():
                self._token = cached
                return cached.token

        headers = {
            "Authorization": f"Basic {self.auth_key}",
            "RqUID": str(uuid.uuid4()),
            "Content-Type": "application/x-www-form-urlencoded",
            "Accept": "application/json",
        }
        try:
            with self._http_client() as client:
                resp = client.post(
                    self.oauth_url,
                    headers=headers,
                    data={"scope": self.scope},
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"GigaChat OAuth HTTP error: {exc}") from exc

        if resp.status_code >= 400:
            raise LLMError(f"GigaChat OAuth returned {resp.status_code}: {resp.text[:500]}")

        body = resp.json()
        token = body.get("access_token")
        expires_at_ms = body.get("expires_at")
        if not token or not expires_at_ms:
            raise LLMError(f"GigaChat OAuth response missing access_token/expires_at: {body}")

        self._token = _CachedToken(token=token, expires_at_s=float(expires_at_ms) / 1000.0)
        with _TOKEN_CACHE_LOCK:
            _TOKEN_CACHE[cache_key] = self._token
        return token

    def _post_chat(
        self,
        *,
        messages: list[dict[str, str]],
        request_id: str | None,
        max_tokens: int | None = None,
    ) -> dict[str, Any]:
        content = self._post_chat_content(
            messages=messages,
            request_id=request_id,
            max_tokens=max_tokens,
        )
        try:
            return _parse_chat_json(content)
        except LLMError as exc:
            if "not valid JSON" not in str(exc):
                raise
            from apps.api.observability.subject_metrics import record_json_validation_failure

            record_json_validation_failure(prompt="chat", request_id=request_id)
            record_llm_call(1)
            retry_messages = [
                *messages,
                {"role": "assistant", "content": content[:8000]},
                {
                    "role": "user",
                    "content": (
                        "Ответ должен быть строго одним JSON-объектом без markdown, "
                        "комментариев и текста до/после. Повтори."
                    ),
                },
            ]
            retry_content = self._post_chat_content(
                messages=retry_messages,
                request_id=request_id,
                max_tokens=max_tokens,
            )
            return _parse_chat_json(retry_content)

    def _post_chat_content(
        self,
        *,
        messages: list[dict[str, Any]],
        request_id: str | None,
        max_tokens: int | None = None,
    ) -> str:
        token = self._get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if request_id:
            headers["X-Request-ID"] = request_id

        settings = get_settings()
        limit = max_tokens if max_tokens is not None else settings.gigachat_max_tokens
        max_tokens = max(256, limit)
        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
            "max_tokens": max_tokens,
        }
        if self.async_mode:
            payload["x-async"] = True

        resp: httpx.Response | None = None
        for attempt in range(self.max_retries + 1):
            try:
                _reserve_chat_slot(self.min_interval_s)
                with self._http_client() as client:
                    resp = client.post(
                        f"{self.api_url}/chat/completions",
                        headers=headers,
                        json=payload,
                    )
            except httpx.TimeoutException as exc:
                if attempt >= self.max_retries:
                    raise LLMError(f"GigaChat chat HTTP error: {exc}") from exc
                time.sleep(min(2.0, 0.5 * (attempt + 1)))
                continue
            except httpx.HTTPError as exc:
                raise LLMError(f"GigaChat chat HTTP error: {exc}") from exc

            if resp is not None and resp.status_code == 429 and attempt < self.max_retries:
                time.sleep(_retry_after_seconds(resp, attempt))
                continue
            break

        if resp is None:
            raise LLMError("GigaChat chat HTTP error: no response")

        if resp.status_code == 401:
            self._token = None
            with _TOKEN_CACHE_LOCK:
                _TOKEN_CACHE.pop((self.oauth_url, self.scope, self.auth_key), None)
            raise LLMError("GigaChat returned 401 — token rejected; cache cleared")
        if resp.status_code >= 400:
            raise LLMError(f"GigaChat returned {resp.status_code}: {resp.text[:500]}")

        body = resp.json()
        record_llm_tokens(_usage_tokens(body))
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"GigaChat response missing choices[0].message.content: {body}") from exc
        return str(content)

    def upload_file(self, *, data: bytes, filename: str, mime_type: str) -> str:
        """Upload a file to GigaChat storage and return its attachment id."""
        token = self._get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        try:
            with self._http_client() as client:
                resp = client.post(
                    f"{self.api_url}/files",
                    headers=headers,
                    data={"purpose": "general"},
                    files={"file": (filename, data, mime_type)},
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"GigaChat file upload HTTP error: {exc}") from exc

        if resp.status_code >= 400:
            raise LLMError(f"GigaChat file upload returned {resp.status_code}: {resp.text[:500]}")

        body = resp.json()
        file_id = body.get("id")
        if not file_id:
            raise LLMError(f"GigaChat file upload response missing id: {body}")
        return str(file_id)

    def delete_file(self, file_id: str) -> None:
        """Best-effort cleanup for temporary OCR uploads."""
        token = self._get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Accept": "application/json",
        }
        try:
            with self._http_client() as client:
                resp = client.post(f"{self.api_url}/files/{file_id}/delete", headers=headers)
        except httpx.HTTPError as exc:
            raise LLMError(f"GigaChat file delete HTTP error: {exc}") from exc
        if resp.status_code >= 400:
            raise LLMError(f"GigaChat file delete returned {resp.status_code}: {resp.text[:500]}")

    def extract_text_from_image(
        self,
        *,
        data: bytes,
        mime_type: str,
        request_id: str | None = None,
    ) -> str:
        """Use a Pro vision-capable model to extract worksheet text from an image."""
        file_id = self.upload_file(data=data, filename=_image_filename(mime_type), mime_type=mime_type)
        try:
            return self._post_chat_content(
                messages=[
                    {
                        "role": "user",
                        "content": (
                            "Извлеки текст учебного задания с изображения. "
                            "Сохрани порядок строк и колонок насколько возможно. "
                            "Верни только распознанный текст без комментариев. "
                            "Если символ не уверен, оставь ближайший читаемый вариант."
                        ),
                        "attachments": [file_id],
                    }
                ],
                request_id=request_id,
            ).strip()
        finally:
            try:
                self.delete_file(file_id)
            except LLMError:
                pass


def _image_filename(mime_type: str) -> str:
    if mime_type == "image/png":
        return "task-image.png"
    if mime_type == "image/jpeg":
        return "task-image.jpg"
    return "task-image"
