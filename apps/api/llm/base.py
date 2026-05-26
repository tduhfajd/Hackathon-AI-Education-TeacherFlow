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


def load_prompt_content(name: str) -> str:
    """Load ``apps/api/prompts/{name}.md`` body without YAML frontmatter."""
    path = PROMPTS_DIR / f"{name}.md"
    if not path.exists():
        raise LLMError(
            f"Prompt template missing at {path}. Live LLM backends require "
            f"prompt files under apps/api/prompts/."
        )
    text = path.read_text(encoding="utf-8")
    if text.startswith("---\n"):
        end = text.find("\n---\n", 4)
        if end != -1:
            return text[end + 5 :].lstrip()
    return text


class LLMError(RuntimeError):
    """Raised for network, HTTP, OAuth, and schema-validation failures."""


def render_messages(
    *,
    prompt: str,
    fixture_id: str,
    variables: dict[str, str] | None = None,
) -> list[dict[str, str]]:
    """Load `apps/api/prompts/{prompt}.md` and substitute placeholders.

    Always substitutes `{fixture_id}` for backwards compatibility with the
    Day 1 contract. `variables` adds any other `{key}` substitutions —
    Day 2+ prompts (analyzer, judges) need to inject the actual task text
    via `{task_text}`, not just the fixture name. Missing keys are
    silently left in the rendered prompt — easier to spot in a failing
    cassette than a silently broken substitution.
    """
    path = PROMPTS_DIR / f"{prompt}.md"
    if not path.exists():
        raise LLMError(
            f"Prompt template missing at {path}. Live LLM backends require "
            f"prompt files under apps/api/prompts/."
        )
    template = path.read_text(encoding="utf-8")
    rendered = template.replace("{fixture_id}", fixture_id)
    for key, value in (variables or {}).items():
        rendered = rendered.replace("{" + key + "}", value)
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
        variables: dict[str, str] | None = None,
    ) -> T: ...
