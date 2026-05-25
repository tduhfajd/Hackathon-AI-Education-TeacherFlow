"""Session report for goldset matrix runs — printed after pytest session."""

from __future__ import annotations

from dataclasses import dataclass, field

from apps.api.eval.goldset_matrix import GoldsetEntry


@dataclass
class GoldsetRow:
    entry: GoldsetEntry
    outcome: str  # passed | failed | skipped | report_only_fail
    detail: str = ""


@dataclass
class GoldsetSessionReport:
    tier: str = "coverage"
    backend: str = "fake"
    rows: list[GoldsetRow] = field(default_factory=list)

    def record(
        self,
        entry: GoldsetEntry,
        outcome: str,
        *,
        detail: str = "",
    ) -> None:
        self.rows.append(GoldsetRow(entry=entry, outcome=outcome, detail=detail))

    def print_summary(self) -> None:
        if not self.rows:
            return
        print("\n── Goldset matrix report ─────────────────────────────────────")
        print(f"  tier={self.tier}  backend={self.backend}  entries={len(self.rows)}")
        print("")
        header = f"{'family':<18} {'dir':<10} {'entry':<22} {'outcome':<16} detail"
        print(header)
        print("-" * len(header))
        for row in sorted(
            self.rows,
            key=lambda r: (r.entry.method_family, r.entry.subject_dir, r.entry.entry_id),
        ):
            e = row.entry
            detail = row.detail[:48] + ("…" if len(row.detail) > 48 else "")
            print(
                f"{e.method_family:<18} {e.subject_dir:<10} {e.path.stem:<22} "
                f"{row.outcome:<16} {detail}"
            )
        blocking = [r for r in self.rows if r.entry.blocking]
        report_only = [r for r in self.rows if not r.entry.blocking]
        passed = [r for r in self.rows if r.outcome == "passed"]
        failed_block = [
            r for r in blocking if r.outcome in {"failed", "report_only_fail"}
        ]
        failed_ro = [r for r in report_only if r.outcome == "report_only_fail"]
        print("")
        if blocking:
            bp = sum(1 for r in blocking if r.outcome == "passed")
            print(
                f"  Blocking ({', '.join(sorted({r.entry.subject_dir for r in blocking}))}): "
                f"{bp}/{len(blocking)} passed"
            )
        if report_only:
            print(f"  Report-only subjects: {len(report_only)} entries tracked")
            if failed_ro:
                print(
                    f"    failures (non-blocking): "
                    f"{', '.join(r.entry.path.stem for r in failed_ro)}"
                )
        elif failed_block:
            print(f"  Blocking failures: {', '.join(r.entry.path.stem for r in failed_block)}")
        print(f"  Total passed: {len(passed)}/{len(self.rows)}")
        print("────────────────────────────────────────────────────────────────\n")


_goldset_report: GoldsetSessionReport | None = None


def get_goldset_report() -> GoldsetSessionReport:
    global _goldset_report
    if _goldset_report is None:
        _goldset_report = GoldsetSessionReport()
    return _goldset_report


def reset_goldset_report() -> None:
    global _goldset_report
    _goldset_report = None
