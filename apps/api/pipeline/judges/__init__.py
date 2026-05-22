"""Judges package — three independent LLM judges + voting layer.

Plan §4 / §3.3. Each judge takes the analyzer output + one variant and
returns a typed verdict. Voting (Day 3 PR #15) combines the three
verdicts into a single keep/reject/repair decision per variant.

Judges:
  - structural (this PR #13): invariants[] preserved? format match?
  - difficulty (PR #14): same Bloom/lexical/numeric range?
  - semantic   (PR #15): not a paraphrase? answer differs? language preserved?
"""

from apps.api.pipeline.judges.difficulty import difficulty_judge
from apps.api.pipeline.judges.difficulty_batch import difficulty_batch_judge
from apps.api.pipeline.judges.semantic import semantic_judge
from apps.api.pipeline.judges.structural import structural_judge
from apps.api.pipeline.judges.structural_batch import structural_batch_judge

__all__ = [
    "difficulty_judge",
    "difficulty_batch_judge",
    "semantic_judge",
    "structural_judge",
    "structural_batch_judge",
]
