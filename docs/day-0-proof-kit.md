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
- **No GigaChat client.** Day 1 work — `apps/api/llm/gigachat_client.py` with semaphore + budget per E3.
- **No test runner.** Day 1 work — `tests/goldset.py` and `tests/antipattern.py` import the YAMLs and assert thresholds.
- **No DB / Docker / FastAPI.** Day 0 is pure data + CLI. Pipeline starts Day 1.

The Day 0 kit is the **contract** that Days 1-7 will satisfy. Build accordingly.

## GigaChat LLM strategy (D10 + D11)

Single live provider — GigaChat Pro + Lite packages — plus offline backends:

| `LLM_BACKEND` | Model (typical) | Mode | Used for |
|---|---|---|---|
| `gigachat` | GigaChat-2 Pro | **sync** | Hot path: analyzer, generator, repair |
| `gigachat` | GigaChat-2 (Lite) | **sync/async** | Judges, inner-loop `eval_prompt.py --live` |
| `gigachat` | Embeddings | **async** | Cheap dedup before semantic judge |
| `fake` | — | — | Unit tests, no network |
| `recorded` | — | — | Replay cassettes (deterministic) |

Role → model mapping lives in `.env.example` (`GIGACHAT_MODEL_*`). Billing: pay-as-you-go or prepaid packages per Sber Studio.

### Why sync in hot path, async in CI

Async halves the price (50%) but routes through GigaChat's async queue — latency goes from ~3-5s/call (sync) to potentially **minutes** under load.

- **Hot path** (teacher request): `GIGACHAT_ASYNC=0`, Pro on heavy steps, Lite on judges.
- **CI / regen**: `GIGACHAT_ASYNC=1` — batch work, half price.

### Goldset gate (D11, non-negotiable)

```
On every PR/commit, CI runs:
    LLM_BACKEND=gigachat GIGACHAT_ASYNC=1 pytest tests/goldset.py tests/antipattern.py

Pass criteria:
    gold-set pass-rate ≥ 80%
    antipattern reject-rate ≥ 80%
```

### How to use day-to-day

```bash
# Inner loop — one prompt × one fixture on live GigaChat (Lite via role env):
LLM_BACKEND=gigachat python3 scripts/eval_prompt.py --prompt analyzer --fixture m01

# Pre-commit OR before pushing:
LLM_BACKEND=gigachat make goldset

# CI (async, half-price): .gitlab-ci.yml sets GIGACHAT_ASYNC=1 on goldset jobs.
```

`apps/api/llm/dispatcher.py` selects the client from `LLM_BACKEND`. `GIGACHAT_ASYNC` toggles sync vs async billing tier on GigaChat calls.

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
