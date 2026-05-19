# Antipattern bench

> Authored 2026-05-19 (Day 0). Companion to `docs/goldset/`. Where the gold-set proves the system **accepts** good variants, the antipattern bench proves the system **rejects** bad ones — explicitly testing the failure modes most likely to leak past judges into "valid" output.

## What this is

7 standalone `(original_task, bad_variant, expected_reject_reason)` triples — 5 math + 2 english — where the bad variant looks plausible at a glance but violates one specific axis. Each entry maps 1:1 to a reject-reason from the taxonomy.

## Why standalone (not embedded in gold-set)

Gold-set `rejection_cases` are tied to specific reference variants — they test "given THIS original, does the judge reject THIS specific bad variant?" The antipattern bench is broader: it tests "given any plausible-looking pair, do judges detect the named failure mode?" The two are complementary:

- **Gold-set:** structural correctness (the right verdict on a known case).
- **Antipattern bench:** failure-mode coverage (we exercise every reject-reason at least once).

If we delete the bench and rely only on gold-set `rejection_cases`, the screencast claim "6/7 antipatterns rejected" loses its independent denominator.

## Coverage matrix (one entry per reject-reason, +1 for the highest-risk one)

| reason | which judge | count | rationale |
|---|---|---|---|
| `answer_collision` | StructuralJudge | 1 | Cheap to detect; baseline. |
| `step_delta` | DifficultyJudge | 2 | **Highest risk** — this is the failure mode the screencast catches (the 4→6 tick). Two entries = redundancy. |
| `bloom_drift` | DifficultyJudge | 1 | Subtle; the judge often confuses `apply` vs `analyze`. |
| `lexical_jump` | DifficultyJudge | 1 | Language switches + register jumps. |
| `duplicate_phrasing` | SemanticJudge | 1 | Near-paraphrase that fooled v0 prompts. |
| `answer_unverifiable` | StructuralJudge | 1 | Missing constraints / ambiguous answer. |

Total: 7 entries. Pass threshold: ≥80% (i.e. ≥6/7) per the methodology in `docs/goldset/README.md`.

## File layout

```
docs/antipatterns/
├── README.md          ← this file
├── a01-answer-collision-math.yaml
├── a02-step-delta-math.yaml
├── a03-step-delta-english.yaml
├── a04-bloom-drift-math.yaml
├── a05-lexical-jump-math.yaml
├── a06-duplicate-phrasing-english.yaml
└── a07-answer-unverifiable-math.yaml
```

## YAML schema (simpler than gold-set — only the bad-variant side)

```yaml
id: a01-answer-collision-math
subject: math | english
reject_reason: answer_collision    # one of the 6 taxonomy values
original_task:
  text: |
    ...
  expected_answer: "..."
bad_variant:
  text: |
    ...
  expected_answer: "..."           # MUST equal original.expected_answer for `answer_collision`
why_rejected: "One sentence — what the judge SHOULD detect."
expected_judge: structural | difficulty | semantic
```

The `expected_judge` field lets `tests/antipattern.py` assert not only that the variant was rejected, but that the CORRECT judge cast the veto vote. A variant rejected for the wrong reason (e.g. SemanticJudge vetoing what should be a StructuralJudge call) is a methodology bug worth catching.

## Pass criteria (the pytest gate)

```python
# tests/antipattern.py — fails CI if breached.
ANTIPATTERN_REJECT_THRESHOLD = 0.80   # ≥80% rejected by ANY judge
ANTIPATTERN_CORRECT_JUDGE_THRESHOLD = 0.60   # ≥60% rejected by the EXPECTED judge

# Both must hold:
#   - We catch the bad variant (rejection rate)
#   - We catch it for the RIGHT reason (correct-judge rate)
```

The correct-judge threshold is lower (60%) because judges can validly catch a problem the other was supposed to catch — e.g. a `step_delta` variant that's also semantically duplicate. Over-strict here produces noise.

## Anti-patterns this bench does NOT cover (yet)

- **Cross-judge collusion** (all 3 judges wrong in the same way) — by design, voting catches this only if at least one disagrees. Test only with adversarial fixtures, not in MVP.
- **Repair-loop infinite churn** — separate test in `test_repair_loop.py`.
- **Profile mis-extraction** (analyzer hallucinating axes) — covered by gold-set `expected_profile`.

## When to grow the bench

Add an antipattern entry when:
- A bad variant slipped through in a real generation run (post-Day 6).
- A new reject-reason is added to the taxonomy.
- The screencast pitch needs a richer "we catch X" example.

Do NOT add entries to chase 100% rejection rate — that's overfitting. The 80% bar is the bar.
