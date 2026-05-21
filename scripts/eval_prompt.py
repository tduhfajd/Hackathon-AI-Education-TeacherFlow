#!/usr/bin/env python3
"""Single-prompt, single-fixture evaluation CLI.

THE ONE THING from DX consensus (X2). Runs one prompt against one fixture
in <3 sec, no Docker, no DB, no GigaChat by default. Used in tight prompt-
iteration loops on Days 3, 5, 6, 10, 12.

Usage:
    make eval-prompt PROMPT=analyzer FIXTURE=m01
    LLM_BACKEND=fake python scripts/eval_prompt.py --prompt analyzer --fixture m01
    LLM_BACKEND=gigachat python scripts/eval_prompt.py --prompt analyzer --fixture m01 --live

By default uses `LLM_BACKEND=fake` — recorded fixture from
`apps/api/prompts/fixtures/{prompt}/{fixture}.json`, validated against the
Pydantic schema for that prompt. `--live` flips to `gigachat` backend (Day
1+ work; raises NotImplementedError today).

Exit codes:
    0 — fixture loaded and validated against schema
    1 — fixture missing or schema mismatch (= the prompt edit broke contract)
    2 — bad CLI args
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(REPO_ROOT))

# Lazy-import after sys.path patch so the script works whether or not the
# package is installed.
from apps.api.llm.base import LLMError  # noqa: E402
from apps.api.llm.dispatcher import get_client  # noqa: E402


# Map prompt name → Pydantic schema. Each entry here is one of the 5 LLM
# JSON contracts from §1.2 of plan.md. Schemas live in `apps/api/schemas/`
# (Day 1 work). Until schemas exist, we use a permissive dict-shaped check.
def _resolve_schema(prompt: str):
    """Return the Pydantic model class for the given prompt name.

    For Day 0, schemas don't exist yet (Day 1 work). Return a permissive
    fallback that accepts any dict — this still proves the fixture loads
    and parses as JSON. Day 1 swaps in real Pydantic models per prompt.
    """
    try:
        # Day 1+: replace with real imports, e.g.
        #   from apps.api.schemas.analyzer import AnalyzerResponse
        #   return {"analyzer": AnalyzerResponse, ...}[prompt]
        from apps.api.schemas import REGISTRY  # type: ignore
        return REGISTRY[prompt]
    except (ImportError, KeyError):
        # Day 0 fallback: permissive model that accepts anything.
        from pydantic import BaseModel

        class _PermissiveDict(BaseModel):
            model_config = {"extra": "allow"}

        return _PermissiveDict


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("--prompt", required=True, help="Prompt name (e.g. analyzer, structural_judge)")
    parser.add_argument("--fixture", required=True, help="Fixture id (e.g. m01, e03)")
    parser.add_argument("--live", action="store_true", help="Use LLM_BACKEND=gigachat (real API call)")
    parser.add_argument("--show-raw", action="store_true", help="Print the raw fixture JSON")
    args = parser.parse_args()

    if args.live:
        os.environ["LLM_BACKEND"] = "gigachat"

    schema = _resolve_schema(args.prompt)
    client = get_client()

    t0 = time.perf_counter()
    try:
        result = client.call(prompt=args.prompt, fixture_id=args.fixture, schema=schema)
    except LLMError as exc:
        backend = os.environ.get("LLM_BACKEND", "fake")
        print(f"FAIL ({backend}): {exc}", file=sys.stderr)
        return 1
    except NotImplementedError as exc:
        print(f"FAIL: {exc}", file=sys.stderr)
        return 1
    elapsed_ms = int((time.perf_counter() - t0) * 1000)

    backend = os.environ.get("LLM_BACKEND", "fake")
    print(f"OK  prompt={args.prompt}  fixture={args.fixture}  backend={backend}  elapsed={elapsed_ms}ms")
    if args.show_raw:
        print(json.dumps(result.model_dump(), ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
