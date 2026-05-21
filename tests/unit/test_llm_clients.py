"""Fast tests for the LLM client layer.

These cover dispatcher routing, schema validation in each backend, and
the auth/configuration guards that fire at client construction. Live
HTTP is mocked via `httpx.MockTransport` so no network is touched.

Real end-to-end tests against CloseRouter / GigaChat live in a separate
suite gated on env vars (`CLOSEROUTER_API_KEY`, `GIGACHAT_AUTH_KEY`)
and will land with the pipeline on Day 2+.
"""

from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from pydantic import BaseModel

from apps.api.llm.base import LLMError, render_messages
from apps.api.llm.dispatcher import get_client
from apps.api.llm.fake_client import FakeLLMClient
from apps.api.llm.recorded_client import RecordedLLMClient


class _PermissiveDict(BaseModel):
    model_config = {"extra": "allow"}


# ---------------------------------------------------------------- dispatcher


@pytest.mark.fast
def test_dispatcher_returns_fake_by_default(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "fake")
    client = get_client()
    assert isinstance(client, FakeLLMClient)


@pytest.mark.fast
def test_dispatcher_routes_recorded(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "recorded")
    client = get_client()
    assert isinstance(client, RecordedLLMClient)


@pytest.mark.fast
def test_dispatcher_rejects_unknown_backend(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "no-such-backend")
    with pytest.raises(LLMError):
        get_client()


@pytest.mark.fast
def test_dispatcher_honors_explicit_arg(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("LLM_BACKEND", "gigachat")  # would normally need a key
    client = get_client("fake")
    assert isinstance(client, FakeLLMClient)


# ---------------------------------------------------------------- recorded


@pytest.mark.fast
def test_recorded_client_raises_on_missing_cassette(tmp_path: Path) -> None:
    client = RecordedLLMClient(cassettes_dir=tmp_path)
    with pytest.raises(LLMError, match="Cassette missing"):
        client.call(prompt="analyzer", fixture_id="nope", schema=_PermissiveDict)


@pytest.mark.fast
def test_recorded_client_validates_cassette(tmp_path: Path) -> None:
    (tmp_path / "analyzer__m01.json").write_text(
        json.dumps({"steps": 2, "answer_form": "число"}),
        encoding="utf-8",
    )
    client = RecordedLLMClient(cassettes_dir=tmp_path)
    result = client.call(prompt="analyzer", fixture_id="m01", schema=_PermissiveDict)
    assert result.model_dump()["steps"] == 2


# ---------------------------------------------------------------- render


@pytest.mark.fast
def test_render_messages_raises_when_prompt_missing() -> None:
    with pytest.raises(LLMError, match="Prompt template missing"):
        render_messages(prompt="does-not-exist-day-1", fixture_id="m01")


# ---------------------------------------------------------------- closerouter


@pytest.mark.fast
def test_closerouter_refuses_construction_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("CLOSEROUTER_API_KEY", raising=False)
    from apps.api.llm.closerouter_client import CloseRouterClient

    with pytest.raises(LLMError, match="CLOSEROUTER_API_KEY"):
        CloseRouterClient()


@pytest.mark.fast
def test_closerouter_parses_chat_response(monkeypatch: pytest.MonkeyPatch, tmp_path: Path) -> None:
    """End-to-end through CloseRouter client with HTTP mocked + prompt file present."""
    monkeypatch.setenv("CLOSEROUTER_API_KEY", "test-key")

    prompt_file = _create_prompt_file(monkeypatch, "echo", "respond with {fixture_id}")
    transport_calls: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        transport_calls.append(request)
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": json.dumps({"answer": "ok"})}}
                ]
            },
        )

    from apps.api.llm import closerouter_client as cr_mod

    _patch_httpx_client(monkeypatch, cr_mod, handler)

    client = cr_mod.CloseRouterClient()
    result = client.call(prompt="echo", fixture_id="m01", schema=_PermissiveDict, request_id="req-1")
    assert result.model_dump()["answer"] == "ok"
    assert transport_calls[0].headers["Authorization"] == "Bearer test-key"
    assert transport_calls[0].headers["X-Request-ID"] == "req-1"

    prompt_file.unlink()


@pytest.mark.fast
def test_closerouter_surfaces_error_request_id(monkeypatch: pytest.MonkeyPatch) -> None:
    """Regression guard: 4xx errors must carry CloseRouter's request_id."""
    monkeypatch.setenv("CLOSEROUTER_API_KEY", "test-key")
    prompt_file = _create_prompt_file(monkeypatch, "echo2", "x")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            402,
            json={
                "error": {
                    "code": "insufficient_balance",
                    "message": "Top up your account",
                    "status": 402,
                    "metadata": {"request_id": "req-abc-123"},
                }
            },
        )

    from apps.api.llm import closerouter_client as cr_mod

    _patch_httpx_client(monkeypatch, cr_mod, handler)

    client = cr_mod.CloseRouterClient()
    with pytest.raises(LLMError, match="req-abc-123"):
        client.call(prompt="echo2", fixture_id="m01", schema=_PermissiveDict)

    prompt_file.unlink()


@pytest.mark.fast
@pytest.mark.parametrize(
    "content",
    [
        # 1. Bare JSON, no fences.
        '{"answer": "ok"}',
        # 2. Fenced JSON, no postscript (current happy-path).
        '```json\n{"answer": "ok"}\n```',
        # 3. Fenced JSON + Claude commentary after closing fence (the regression).
        '```json\n{"answer": "ok"}\n```\n\nПересмотрю: 54÷6=9 (без остатка ✓).',
        # 4. Bare JSON + trailing prose with no fences at all.
        '{"answer": "ok"}\n\nДополнительно: всё корректно.',
        # 5. JSON whose string values contain literal braces — must not throw off the brace counter.
        '```json\n{"answer": "ok", "reasoning": "формат {a/b} от c сохранён"}\n```\n\nКомментарий.',
        # 6. Trailing comma before closing brace (m10-ratio regression).
        '```json\n{"answer": "ok", "score": 9,}\n```',
        # 7. Trailing comma inside a nested array.
        '```json\n{"answer": "ok", "items": [1, 2, 3,]}\n```',
        # 8. Trailing comma + string value that itself contains ",}" — comma in string must survive.
        '```json\n{"answer": "ok", "reasoning": "a, b, c",}\n```',
    ],
)
def test_closerouter_extracts_json_with_trailing_postscript(
    monkeypatch: pytest.MonkeyPatch, content: str
) -> None:
    """Regression: Claude appends commentary after the JSON block. Parser must ignore it."""
    monkeypatch.setenv("CLOSEROUTER_API_KEY", "test-key")
    prompt_file = _create_prompt_file(monkeypatch, "echo3", "x")

    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"choices": [{"message": {"content": content}}]},
        )

    from apps.api.llm import closerouter_client as cr_mod

    _patch_httpx_client(monkeypatch, cr_mod, handler)

    client = cr_mod.CloseRouterClient()
    result = client.call(prompt="echo3", fixture_id="m01", schema=_PermissiveDict)
    assert result.model_dump()["answer"] == "ok"

    prompt_file.unlink()


# ---------------------------------------------------------------- gigachat


@pytest.mark.fast
def test_gigachat_refuses_construction_without_key(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("GIGACHAT_AUTH_KEY", raising=False)
    from apps.api.llm.gigachat_client import GigaChatClient

    with pytest.raises(LLMError, match="GIGACHAT_AUTH_KEY"):
        GigaChatClient()


@pytest.mark.fast
def test_gigachat_oauth_and_chat(monkeypatch: pytest.MonkeyPatch) -> None:
    """OAuth → cached token → chat. All HTTP mocked."""
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "Zm9vOmJhcg==")
    monkeypatch.delenv("GIGACHAT_CA_BUNDLE", raising=False)

    prompt_file = _create_prompt_file(
        monkeypatch,
        "judge_difficulty",
        "evaluate {fixture_id}: {task_text}",
    )
    requests_seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append(request)
        if "oauth" in str(request.url):
            return httpx.Response(
                200,
                json={
                    "access_token": "ya29.token",
                    "expires_at": (1_700_000_000 + 3600) * 1000,  # far future
                },
            )
        return httpx.Response(
            200,
            json={
                "choices": [
                    {"message": {"content": "```json\n{\"verdict\": \"pass\",}\n```"}}
                ]
            },
        )

    from apps.api.llm import gigachat_client as gc_mod

    _patch_httpx_client(monkeypatch, gc_mod, handler)
    # Freeze time well before the token expiry so `is_fresh` returns True.
    monkeypatch.setattr(gc_mod.time, "time", lambda: 1_700_000_000.0)

    client = gc_mod.GigaChatClient()
    result = client.call(
        prompt="judge_difficulty",
        fixture_id="m01",
        schema=_PermissiveDict,
        variables={"task_text": "2+2="},
    )
    assert result.model_dump()["verdict"] == "pass"
    # 2 requests: oauth + chat
    assert len(requests_seen) == 2
    assert "oauth" in str(requests_seen[0].url)
    assert requests_seen[1].headers["Authorization"] == "Bearer ya29.token"
    chat_payload = json.loads(requests_seen[1].content)
    assert chat_payload["messages"][0]["content"] == "evaluate m01: 2+2="

    # Second call must reuse cached token — no additional OAuth round-trip.
    client.call(prompt="judge_difficulty", fixture_id="m01", schema=_PermissiveDict)
    assert len(requests_seen) == 3  # only one extra chat call

    prompt_file.unlink()


@pytest.mark.fast
def test_gigachat_image_ocr_uploads_attaches_and_deletes(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """Vision OCR path: upload file → chat with attachment → delete file."""
    monkeypatch.setenv("GIGACHAT_AUTH_KEY", "Zm9vOmJhcg==")
    monkeypatch.delenv("GIGACHAT_CA_BUNDLE", raising=False)
    requests_seen: list[httpx.Request] = []

    def handler(request: httpx.Request) -> httpx.Response:
        requests_seen.append(request)
        url = str(request.url)
        if "oauth" in url:
            return httpx.Response(
                200,
                json={
                    "access_token": "ya29.token",
                    "expires_at": (1_700_000_000 + 3600) * 1000,
                },
            )
        if url.endswith("/files"):
            assert b'name="purpose"\r\n\r\ngeneral' in request.content
            return httpx.Response(200, json={"id": "file-123"})
        if url.endswith("/chat/completions"):
            payload = json.loads(request.content)
            assert payload["model"] == "GigaChat-2-Pro"
            assert payload["messages"][0]["attachments"] == ["file-123"]
            return httpx.Response(
                200,
                json={"choices": [{"message": {"content": "1+1=\n2+2="}}]},
            )
        if url.endswith("/files/file-123/delete"):
            return httpx.Response(200, json={"deleted": True})
        raise AssertionError(f"unexpected URL: {url}")

    from apps.api.llm import gigachat_client as gc_mod

    _patch_httpx_client(monkeypatch, gc_mod, handler)
    monkeypatch.setattr(gc_mod.time, "time", lambda: 1_700_000_000.0)

    client = gc_mod.GigaChatClient(model="GigaChat-2-Pro")
    text = client.extract_text_from_image(data=b"png", mime_type="image/png")

    assert text == "1+1=\n2+2="
    assert [str(r.url).split("/api/v1")[-1] for r in requests_seen[1:]] == [
        "/files",
        "/chat/completions",
        "/files/file-123/delete",
    ]


# ---------------------------------------------------------------- helpers


def _create_prompt_file(monkeypatch: pytest.MonkeyPatch, name: str, body: str) -> Path:
    """Drop a prompt file under apps/api/prompts/ for the duration of the test."""
    from apps.api.llm.base import PROMPTS_DIR

    PROMPTS_DIR.mkdir(parents=True, exist_ok=True)
    path = PROMPTS_DIR / f"{name}.md"
    path.write_text(body, encoding="utf-8")
    return path


def _patch_httpx_client(
    monkeypatch: pytest.MonkeyPatch,
    module: object,
    handler,
) -> None:
    """Patch `module.httpx.Client` so the client's instances use MockTransport."""
    transport = httpx.MockTransport(handler)
    original_client = httpx.Client

    def _fake_client(*args, **kwargs):  # type: ignore[no-untyped-def]
        kwargs.pop("verify", None)  # MockTransport doesn't care about TLS
        return original_client(transport=transport, **kwargs)

    monkeypatch.setattr(module.httpx, "Client", _fake_client)
