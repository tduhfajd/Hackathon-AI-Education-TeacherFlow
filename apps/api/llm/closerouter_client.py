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
        self.timeout_s = timeout_s or float(os.environ.get("CLOSEROUTER_TIMEOUT_S", "120"))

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
                resp = self._post_with_timeout_retry(client, headers=headers, payload=payload)
        except httpx.HTTPError as exc:
            raise LLMError(f"CloseRouter HTTP error: {exc}") from exc

        if resp.status_code >= 400:
            raise LLMError(_format_closerouter_error(resp))

        body = resp.json()
        try:
            content = body["choices"][0]["message"]["content"]
        except (KeyError, IndexError, TypeError) as exc:
            raise LLMError(f"CloseRouter response missing choices[0].message.content: {body}") from exc

        extracted = _extract_json_object(content)

        try:
            return json.loads(extracted)
        except json.JSONDecodeError:
            # Claude occasionally emits JS-style trailing commas (`..., }`).
            # The state machine has already isolated a balanced object, so
            # scrubbing `,` before `}` / `]` outside of string literals is
            # safe and avoids a wasted retry round-trip.
            scrubbed = _strip_trailing_commas(extracted)
            try:
                return json.loads(scrubbed)
            except json.JSONDecodeError as exc:
                raise LLMError(
                    f"CloseRouter content is not valid JSON: {content[:500]}"
                ) from exc


    def _post_with_timeout_retry(
        self,
        client: httpx.Client,
        *,
        headers: dict[str, str],
        payload: dict[str, Any],
    ) -> httpx.Response:
        """POST with one retry on ReadTimeout — and only on ReadTimeout.

        Antipattern runs do ~80 sequential round-trips against CloseRouter;
        tail latency from rate-limiting bumps a few of them over the
        timeout even at 120s. A single retry is the cheapest mitigation
        (exponential backoff would multiply test wallclock for what is
        almost always a transient slow response). Other HTTP errors
        (4xx, connect failures, malformed responses) are not retried —
        they aren't transient.
        """
        url = f"{self.base_url}/chat/completions"
        try:
            return client.post(url, headers=headers, json=payload)
        except httpx.ReadTimeout:
            return client.post(url, headers=headers, json=payload)


def _extract_json_object(content: str) -> str:
    """Return the first balanced top-level JSON object found in `content`.

    Claude often wraps JSON in ```json fences AND/OR appends commentary
    after the closing fence ("Пересмотрю: 54÷6=9..."). A regex split on
    fences is unsafe — JSON string values can contain `{}` (e.g.
    `"reasoning": "формат {a/b}..."`), so we walk char-by-char tracking
    string state + escape sequences.

    Falls back to `content.strip()` if no balanced object found; the
    subsequent `json.loads` then surfaces a clean parse error.
    """
    s = content.strip()
    start = s.find("{")
    if start == -1:
        return s

    depth = 0
    in_string = False
    escape = False
    for i in range(start, len(s)):
        c = s[i]
        if escape:
            escape = False
            continue
        if c == "\\" and in_string:
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            continue
        if in_string:
            continue
        if c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return s[start : i + 1]
    return s


def _strip_trailing_commas(s: str) -> str:
    """Remove `,` immediately before `}` or `]`, ignoring string contents.

    JSON forbids trailing commas; Claude sometimes emits JS-style output
    like `{"a": 1, }`. Walk char-by-char to skip commas inside string
    literals (e.g. `"foo, bar"` must stay intact).
    """
    out: list[str] = []
    in_string = False
    escape = False
    for i, c in enumerate(s):
        if escape:
            out.append(c)
            escape = False
            continue
        if c == "\\" and in_string:
            out.append(c)
            escape = True
            continue
        if c == '"':
            in_string = not in_string
            out.append(c)
            continue
        if not in_string and c == ",":
            # Look ahead past whitespace for `}` or `]`.
            j = i + 1
            while j < len(s) and s[j] in " \t\n\r":
                j += 1
            if j < len(s) and s[j] in "}]":
                continue  # drop the comma
        out.append(c)
    return "".join(out)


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
