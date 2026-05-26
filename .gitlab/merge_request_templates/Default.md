# Merge Request

## What & why

<!-- One paragraph: what changes and why now. Link the plan section
     (e.g. plan §1.2, Day 3) if this comes from the roadmap. -->

## Scope

<!-- Bullet list of concrete changes. Keep MRs small — one logical change. -->

-
-

## How to verify

<!-- Commands the reviewer (or you, before pushing) should run.
     If UI: screenshots or a one-line description of what to click. -->

```bash
# example:
# make test-fast
# curl localhost:8000/healthz
```

## Self-review checklist

Before requesting review, walk through this list. Tick what applies; strike through
what genuinely does not apply with a one-line reason. AI agents: do not skip this —
the orchestrator depends on a truthful tick, not a polished MR.

### Methodology & contracts (see `README.md`, `docs/difficulty-methodology.md`)

- [ ] All new LLM calls go through `apps.api.llm.LLMClient.call(schema=...)` — no raw
      `httpx` to GigaChat outside `apps/api/llm/`.
- [ ] If I changed a prompt: bumped its `version:` frontmatter and recorded the new
      `prompt_versions_json` shape in tests.
- [ ] If I changed a YAML policy: bumped `policy_version`.
- [ ] If I changed the methodology (goldset / antipatterns / thresholds): ran
      `scripts/regen_goldset.py` and committed the refreshed cassettes.
- [ ] Goldset gate (`make goldset`) still passes locally OR I have a recorded reason
      why it temporarily can't (e.g. methodology change deliberately raises the bar).

### Tests

- [ ] `make test-fast` passes in <5 seconds.
- [ ] New code paths have unit tests OR a fixture under `apps/api/prompts/fixtures/`.
- [ ] No new test depends on a live network call when `LLM_BACKEND=fake`.

### Code quality

- [ ] `ruff check` passes; `mypy` is clean for changed files.
- [ ] No accidental `print()`, `console.log`, commented-out debug blocks.
- [ ] No new files >300 lines without a reason in the description.
- [ ] No secrets committed. `.env.example` updated if a new env var was added.

### Plan alignment

- [ ] Change matches the product scope described in `README.md` OR is a bug fix to
      already-shipped behaviour.
- [ ] Change does not break the goldset / antipattern CI gate without justification.
- [ ] If this is scope creep, I have a one-line justification in **What & why** above.

### Documentation

- [ ] Updated `README.md` if I changed deploy, `make` targets, or required env vars.
- [ ] Updated tracked docs (`docs/difficulty-methodology.md`, `docs/research.md`,
      `docs/goldset/`, `docs/antipatterns/`) if methodology or testing changed.

## Risk & rollback

<!-- One sentence: what's the worst that can happen, and how do we revert?
     For DB migrations: confirm `alembic downgrade -1` works locally. -->

## Related

<!-- Links: plan section, prior MR, issue, teacher-review note. -->
