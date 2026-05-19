"""Shared LLM client primitives.

`LLMClient` is the contract every backend implements. Plan §1.2:
`call(prompt, schema=PydanticModel)` returns a validated Pydantic model;
on `ValidationError` live backends retry once with a tightening hint;
fake/recorded backends never retry (their output is static).

`LLMError` is the single exception type the pipeline catches — wraps
network errors, HTTP errors, schema-validation failures, and OAuth
problems so callers don't need to discriminate.

`render_prompt` is a thin helper used by live backends: load a prompt
template from `apps/api/prompts/`, substitute `{key}` placeholders. Real
template engine (jinja, frontmatter) lands when prompts ship in Day 2+.
For Day 1 the live backends accept a pre-rendered string.
"""

from __future__ import annotations

from pathlib import Path
from typing import Protocol, TypeVar, runtime_checkable

from pydantic import BaseModel

T = TypeVar("T", bound=BaseModel)

PROMPTS_DIR = Path(__file__).resolve().parent.parent / "prompts"


class LLMError(RuntimeError):
    """Raised for network, HTTP, OAuth, and schema-validation failures."""


def render_messages(*, prompt: str, fixture_id: str) -> list[dict[str, str]]:
    """Load `apps/api/prompts/{prompt}.md` and substitute `{fixture_id}`.

    Day 1 PR #4 — prompts don't exist yet (land Day 2). Missing template
    raises `LLMError` so live calls can't silently succeed with an empty
    body. Real template engine (jinja, frontmatter parsing) arrives with
    the prompts.
    """
    path = PROMPTS_DIR / f"{prompt}.md"
    if not path.exists():
        raise LLMError(
            f"Prompt template missing at {path}. Live LLM backends require "
            f"prompt files under apps/api/prompts/ — these land in Day 2."
        )
    template = path.read_text(encoding="utf-8")
    rendered = template.replace("{fixture_id}", fixture_id)
    return [{"role": "user", "content": rendered}]


@runtime_checkable
class LLMClient(Protocol):
    """The single interface every backend implements.

    `prompt` is the prompt-template name (e.g. "analyzer"). Live backends
    resolve it to a file under `apps/api/prompts/`. Fake/recorded backends
    use it as a fixture-lookup key.

    `fixture_id` is the input identifier (e.g. "m01"). Live backends pass
    it to the rendered prompt as `{fixture_id}` and to the cassette
    recorder. Fake/recorded backends use it to find a canned response.

    `schema` is a Pydantic v2 model the response is validated against.
    Returns an instance of that model. On validation failure raises
    `LLMError` (live backends retry once before raising).

    `request_id` is the correlation ID echoed in logs and HTTP headers so
    a failed generation can be traced end-to-end (see plan §1.2).
    """

    def call(
        self,
        *,
        prompt: str,
        fixture_id: str,
        schema: type[T],
        request_id: str | None = None,
    ) -> T: ...
