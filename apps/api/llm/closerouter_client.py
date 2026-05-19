"""CloseRouter LLM client — Anthropic Claude via OpenAI-compatible API.

Used as the **dev-loop** backend on Days 3-7 (plan D11). Faster
iteration than GigaChat (no OAuth dance, no certificate pinning) and
gives prompt-engineering signal that cross-checks against the prod
backend on goldset.

Cross-check rule (CLAUDE.md): a prompt that passes on `closerouter` MUST
also pass on `gigachat`. Goldset CI runs both.

Day 1 PR #4 ships the HTTP plumbing only — actual prompt rendering
arrives Day 2 with `apps/api/prompts/*.md`. Until then `call()` raises
`LLMError` with a "prompt file missing" message so it can't silently
succeed against an empty template.
"""

from __future__ import annotations

import json
import os
from typing import Any, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from apps.api.llm.base import LLMError, render_messages

T = TypeVar("T", bound=BaseModel)


class CloseRouterClient:
    """Synchronous OpenAI-compatible chat client.

    Async variant lands when the pipeline (Day 2) actually needs
    concurrency — current callers are tests + scripts/eval_prompt.py.
    """

    def __init__(
        self,
        *,
        api_key: str | None = None,
        base_url: str | None = None,
        model: str | None = None,
        timeout_s: float | None = None,
    ) -> None:
        self.api_key = api_key or os.environ.get("CLOSEROUTER_API_KEY", "")
        self.base_url = (base_url or os.environ.get(
            "CLOSEROUTER_BASE_URL", "https://api.closerouter.dev/v1"
        )).rstrip("/")
        self.model = model or os.environ.get("CLOSEROUTER_MODEL", "claude-sonnet-4-6")
        self.timeout_s = timeout_s or float(os.environ.get("CLOSEROUTER_TIMEOUT_S", "30"))

        if not self.api_key:
            raise LLMError(
                "CLOSEROUTER_API_KEY is not set — refusing to construct CloseRouterClient. "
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
                    f"CloseRouter response failed schema validation after 1 retry "
                    f"for {schema.__name__}: {second_err}"
                ) from second_err

    def _post_chat(
        self,
        *,
        messages: list[dict[str, str]],
        request_id: str | None,
    ) -> dict[str, Any]:
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        if request_id:
            headers["X-Request-ID"] = request_id

        payload = {
            "model": self.model,
            "messages": messages,
        }

        try:
            with httpx.Client(timeout=self.timeout_s) as client:
                resp = client.post(
                    f"{self.base_url}/chat/completions",
                    headers=headers,
                    json=payload,
                )
        except httpx.HTTPError as exc:
            raise LLMError(f"CloseRouter HTTP error: {exc}") from exc

        if resp.status_code >= 400:
            raise LLMError(_format_closerouter_error(resp))

        body = resp.json()
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"CloseRouter response missing choices[0].message.content: {body}") from exc

        content = _strip_code_fences(content)

        try:
            return json.loads(content)
        except json.JSONDecodeError as exc:
            raise LLMError(
                f"CloseRouter content is not valid JSON: {content[:500]}"
            ) from exc


def _strip_code_fences(content: str) -> str:
    """Strip markdown code fences Claude likes to wrap JSON in.

    Claude (and other chat models) routinely returns ```json\\n{...}\\n```
    even with explicit "respond with JSON only" instructions. Stripping
    fences here is cheaper than a retry round-trip.
    """
    s = content.strip()
    if s.startswith("```"):
        # Drop opening fence + optional language tag, then closing fence.
        first_newline = s.find("\n")
        if first_newline != -1:
            s = s[first_newline + 1 :]
        if s.endswith("```"):
            s = s[:-3]
    return s.strip()


def _format_closerouter_error(resp: httpx.Response) -> str:
    """Surface CloseRouter's `error.metadata.request_id` when present.

    Docs say errors return `{error: {code, message, status, metadata.request_id}}`
    and recommend logging request_id for support requests.
    """
    try:
        err = resp.json().get("error") or {}
        code = err.get("code", "?")
        msg = err.get("message", resp.text[:300])
        rid = (err.get("metadata") or {}).get("request_id", "-")
        return f"CloseRouter {resp.status_code} {code} (request_id={rid}): {msg}"
    except (json.JSONDecodeError, AttributeError):
        return f"CloseRouter returned {resp.status_code}: {resp.text[:500]}"
