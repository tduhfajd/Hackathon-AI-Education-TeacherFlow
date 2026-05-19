# Day 0 — Proof Kit & Dev Loop

> Authored 2026-05-19. This document is the entry point to the methodology kit produced on Day 0 (per plan §2). Future Claude sessions should read this BEFORE touching `apps/api/` — the kit defines the contract that pipeline code on Days 1-7 will conform to.

## Why "Day 0" exists

The plan's §1.5 EvaluationView pitch and the screencast §6 both rest on one claim: *we have an objective methodology gate that catches bad variants before users see them*. Day 0 builds that gate. If Day 0 ships a half-baked gold-set, every subsequent day either (a) papers over it with vibes or (b) reworks it — both bad. So Day 0 is built first, then the pipeline is built to its contract.

## What's in the kit

| Artifact | Path | Purpose |
|---|---|---|
| Gold-set methodology | `docs/goldset/README.md` | What the gold-set is, why 15 entries, when to regenerate |
| Gold-set schema | `docs/goldset/schema.md` | YAML shape spec |
| 10 math fixtures | `docs/goldset/math/m01..m10.yaml` | 5-6 класс — fractions, percent, equations, decimals, proportion, area, GCD, mixed fractions, word problems, ratios |
| 5 english fixtures | `docs/goldset/english/e01..e05.yaml` | A2 — present simple, past simple, articles, plurals, prepositions |
| Antipattern methodology | `docs/antipatterns/README.md` | What the bench is, coverage matrix, pass criteria |
| 7 antipattern fixtures | `docs/antipatterns/a01..a07.yaml` | One per reject-reason (+1 extra for `step_delta`) |
| Eval CLI | `scripts/eval_prompt.py` | Inner loop — single prompt × single fixture in <3 sec |
| Fake LLM client | `apps/api/llm/fake_client.py` | `LLM_BACKEND=fake|recorded|gigachat` switching |
| Fixture stub | `apps/api/prompts/fixtures/analyzer/m01.json` | Smoke-test fixture; proves CLI runs end-to-end |
| Regen stub | `scripts/regen_goldset.py` | Day 1 placeholder — fails loudly until Day 1 implements it |

## How the pieces fit together

```
                  ┌─────────────────────────┐
                  │  docs/goldset/*.yaml    │  ← human-curated truth
                  │  docs/antipatterns/*    │
                  └──────────┬──────────────┘
                             │ load + render prompt
                             ▼
                  ┌─────────────────────────┐
                  │  apps/api/prompts/      │  ← Day 1+ Jinja2 templates
                  │     analyzer.txt        │
                  │     judges/*.txt        │
                  └──────────┬──────────────┘
                             │ call(schema=PydanticModel)
                             ▼
                  ┌─────────────────────────┐
                  │  apps/api/llm/          │
                  │   fake_client.py (Day0) │  ← LLM_BACKEND switch
                  │   gigachat.py (Day 1)   │
                  └──────────┬──────────────┘
                             │ JSON
                             ▼
                  ┌─────────────────────────┐
                  │  Pydantic validation    │  ← every LLM call goes through here
                  └──────────┬──────────────┘
                             │ typed result
                             ▼
                  ┌─────────────────────────┐
                  │  tests/goldset.py       │  ← pytest gate (≥80% / ≥80%)
                  │  tests/antipattern.py   │
                  └─────────────────────────┘
```

The contract is: **every LLM call in the codebase goes through `LLMClient.call(schema=...)`**. No raw prompt strings sent to GigaChat from anywhere except `apps/api/llm/`. This is what makes the gate enforceable — the test bench can swap `LLM_BACKEND=recorded` and replay deterministic responses without changing pipeline code.

## How to use Day 0 deliverables

### Inner loop — iterating on a single prompt

```bash
# Edit apps/api/prompts/analyzer.txt
# Then verify the fixture still validates:
python3 scripts/eval_prompt.py --prompt analyzer --fixture m01

# Or via Make once Day 1 lands the Makefile:
make eval-prompt PROMPT=analyzer FIXTURE=m01
```

Target: <3 seconds round-trip. If it goes >3 seconds, you've accidentally added a real LLM call somewhere — fix it.

### Outer loop — running the full gate

Day 1 wires this into `pytest`:

```bash
pytest tests/goldset.py tests/antipattern.py
# Fails CI if pass-rate <80% on goldset OR reject-rate <80% on antipattern.
```

### When you change the methodology

1. Edit a YAML under `docs/goldset/` or `docs/antipatterns/`.
2. Bump `policy_version` in `apps/api/policies/_base.yaml` (Day 1 work).
3. Run `python3 scripts/regen_goldset.py` to refresh fixtures and cassettes (Day 1+ — Day 0 stub fails loudly).
4. Open PR. CI re-runs the gate; if pass-rate dropped below 80%, the PR is blocked.

## What Day 0 deliberately did NOT do

- **No Pydantic schemas.** Day 1 work — schemas live under `apps/api/schemas/`. Day 0 uses a permissive fallback so the CLI runs without them.
- **No real prompts.** Day 1 work — `apps/api/prompts/*.txt` lands with the analyzer + 3 judges + repair templates.
- **No GigaChat client.** Day 1 work — `apps/api/llm/gigachat.py` with semaphore + budget per E3.
- **No CloseRouter client.** Day 1 work — `apps/api/llm/closerouter.py` for dev-loop iteration per D11.
- **No test runner.** Day 1 work — `tests/goldset.py` and `tests/antipattern.py` import the YAMLs and assert thresholds.
- **No DB / Docker / FastAPI.** Day 0 is pure data + CLI. Pipeline starts Day 1.

The Day 0 kit is the **contract** that Days 1-7 will satisfy. Build accordingly.

## Dual-track LLM strategy (D10 + D11)

The plan locks two complementary backends + sync/async billing split:

| Backend | Model | Mode | Used for | Cost (PAYG) |
|---|---|---|---|---|
| `closerouter` | Claude Sonnet 4.5 | — | Inner-loop prompt iteration (Days 3-7) | ~$3/1M |
| `gigachat` | GigaChat-2 Max | **sync** | Hot path: live teacher request (analyzer + judges + repair) | 650 ₽/M |
| `gigachat` | GigaChat-2 Max | **async** | CI gold-set, regen_goldset.py, offline experiments | 325 ₽/M |
| `gigachat` | GigaChat-2 Lite | **async** | Semantic-judge dedup tier in CI/offline | 32.5 ₽/M |
| `gigachat` | Embeddings | **async** | Cheap dedup before semantic LLM | 7 ₽/M |
| `fake` | — | — | Unit tests, no network | free |
| `recorded` | — | — | Replay cassettes (deterministic) | free |

**Billing model:** pay-as-you-go (legal-tariffs) — actual usage with 600 ₽/month minimum. No upfront packages.

### Why sync in hot path, async in CI

Async halves the price (50%) but routes through GigaChat's async queue — latency goes from ~3-5s/call (sync) to potentially **minutes** under load. Trade-off:

- **Hot path** (teacher uploads task, sees variants in EvaluationView): sync. Latency budget 60s wall-clock per plan E3. Can't risk async queue stalling.
- **CI / regen / dev experiments**: async. Nobody's waiting on a stopwatch; pay half.

Implementation note for Day 1+: `LLMClient.call(..., async_mode=True)` flag passes through to GigaChat's `/async` endpoint with polling. Default `async_mode=False` for hot path. The `pytest tests/goldset.py` runner sets `async_mode=True` automatically (it's batch work).

### Why two live backends instead of just GigaChat

CloseRouter+Claude gives faster, more reliable JSON during prompt iteration — but **a prompt that works on Claude can break on GigaChat**. Different models, different tokenizers, different sensitivity to instruction format. Fixing this on Day 13 = no demo. Fixing it on Day 2 = ~30 minutes of tweaking.

### The cross-check rule (D11, non-negotiable)

```
On every PR/commit, CI runs:
    LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py tests/antipattern.py

Pass criteria (unchanged from Day 0):
    gold-set pass-rate ≥ 80%
    antipattern reject-rate ≥ 80%

If gate breaks on GigaChat but passes on closerouter:
    → That's a prompt-portability bug, not a methodology bug
    → Fix the prompt, not the gate
```

Async mode in CI keeps the cross-check cheap (~325 ₽/M instead of 650 ₽/M) — at ~15K tokens × 22 fixtures × ~5 PRs/day = ~1.65M tokens/day = **~540 ₽/day** when you're pushing actively. With the 600 ₽/month minimum, light push days are free; heavy push days bill at actual usage.

### How to use day-to-day

```bash
# Day 3+ inner loop — fast iteration on Claude (fastest, no GigaChat tokens):
LLM_BACKEND=closerouter python3 scripts/eval_prompt.py --prompt analyzer --fixture m01

# Pre-commit OR before pushing — sanity check on real GigaChat (sync, fast):
LLM_BACKEND=gigachat make goldset

# CI does this automatically on every PR (async, half-price):
# .github/workflows/goldset.yml runs `LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest`.
```

The `LLM_BACKEND` env switches between four backends in `apps/api/llm/fake_client.py` (Day 0 has the dispatcher; Day 1+ implements `closerouter` and `gigachat` actually calling out). The `GIGACHAT_ASYNC` env flag (Day 1+) toggles sync vs async billing tier.

## File inventory (one-line check)

```bash
ls docs/goldset/math/        # 10 files
ls docs/goldset/english/     # 5 files
ls docs/antipatterns/*.yaml  # 7 files
ls scripts/                  # eval_prompt.py + regen_goldset.py
ls apps/api/llm/             # fake_client.py + __init__.py
ls apps/api/prompts/fixtures/analyzer/   # m01.json (smoke fixture)
```

Day 0 is complete when all six lines above show the expected counts AND `python3 scripts/eval_prompt.py --prompt analyzer --fixture m01` exits 0 with `OK` in <1 second. As of authoring time, both conditions hold.
