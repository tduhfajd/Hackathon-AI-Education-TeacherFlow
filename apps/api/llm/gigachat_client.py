"""GigaChat LLM client — production hot-path + CI cross-check (plan D10).

OAuth2 flow:
  1. POST {GIGACHAT_OAUTH_URL} with Basic auth (`GIGACHAT_AUTH_KEY` is
     base64(client_id:client_secret), exactly the string Sber gives in
     Personal Cabinet). Body: `scope=GIGACHAT_API_B2B`. Headers must
     include a fresh `RqUID` (uuid4).
  2. Response: `{access_token, expires_at}` — `expires_at` is unix-ms.
  3. Cache the token until 30s before expiry; refresh on miss.

Chat:
  POST {GIGACHAT_API_URL}/chat/completions with Bearer token. Same
  OpenAI-compatible shape as CloseRouter.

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
until then `call()` raises `LLMError` with a "prompt file missing"
pointer, just like CloseRouter.
"""

from __future__ import annotations

import json
import os
import time
import uuid
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from apps.api.llm.base import LLMError, render_messages
from apps.api.llm.closerouter_client import _extract_json_object, _strip_trailing_commas

T = TypeVar("T", bound=BaseModel)


class _CachedToken:
    __slots__ = ("token", "expires_at_s")

    def __init__(self, token: str, expires_at_s: float) -> None:
        self.token = token
        self.expires_at_s = expires_at_s

    def is_fresh(self, *, skew_s: float = 30.0) -> bool:
        return time.time() + skew_s < self.expires_at_s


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
        timeout_s: float = 30.0,
    ) -> None:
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
        self.ca_bundle = ca_bundle if ca_bundle is not None else os.environ.get("GIGACHAT_CA_BUNDLE", "")
        self.timeout_s = timeout_s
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
    ) -> T:
        messages = render_messages(prompt=prompt, fixture_id=fixture_id, variables=variables)
        raw = self._post_chat(messages=messages, request_id=request_id)
        try:
            return schema.model_validate(raw)
        except ValidationError as first_err:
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
            raw_retry = self._post_chat(messages=retry_messages, request_id=request_id)
            try:
                return schema.model_validate(raw_retry)
            except ValidationError as second_err:
                raise LLMError(
                    f"GigaChat response failed schema validation after 1 retry "
                    f"for {schema.__name__}: {second_err}"
                ) from second_err

    def _http_client(self) -> httpx.Client:
        verify: bool | str = self.ca_bundle if self.ca_bundle else True
        return httpx.Client(timeout=self.timeout_s, verify=verify)

    def _get_token(self) -> str:
        if self._token and self._token.is_fresh():
            return self._token.token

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
        return token

    def _post_chat(
        self,
        *,
        messages: list[dict[str, str]],
        request_id: str | None,
    ) -> dict[str, Any]:
        content = self._post_chat_content(messages=messages, request_id=request_id)

        extracted = _extract_json_object(content)

        try:
            return json.loads(extracted)
        except json.JSONDecodeError:
            scrubbed = _strip_trailing_commas(extracted)
            try:
                return json.loads(scrubbed)
            except json.JSONDecodeError as exc:
                raise LLMError(f"GigaChat content is not valid JSON: {content[:500]}") from exc

    def _post_chat_content(
        self,
        *,
        messages: list[dict[str, Any]],
        request_id: str | None,
    ) -> str:
        token = self._get_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if request_id:
            headers["X-Request-ID"] = request_id

        payload: dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }
        if self.async_mode:
            payload["x-async"] = True

        try:
            with self._http_client() as client:
                resp = client.post(
                    f"{self.api_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"GigaChat chat HTTP error: {exc}") from exc

        if resp.status_code == 401:
            self._token = None
            raise LLMError("GigaChat returned 401 — token rejected; cache cleared")
        if resp.status_code >= 400:
            raise LLMError(f"GigaChat returned {resp.status_code}: {resp.text[:500]}")

        body = resp.json()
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
