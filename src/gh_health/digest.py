"""Weekly health digest generator for gh-health.

Builds a compact Markdown digest from raw workflow-run dicts: one
overall line plus one line per workflow with totals and success rate.
Pure: the caller supplies the runs and the label; no clock is read.
"""

from __future__ import annotations

from .report import summarize_runs


def build_digest(runs: list[dict], week_label: str) -> str:
    health = summarize_runs(runs)
    total = sum(h.total for h in health)
    succeeded = sum(h.succeeded for h in health)
    failed = sum(h.failed for h in health)
    lines = [
        f"# Workflow health digest — {week_label}",
        "",
        f"Overall: {total} run(s), {succeeded} succeeded, {failed} failed "
        f"across {len(health)} workflow(s).",
        "",
    ]
    for h in health:
        lines.append(
            f"- **{h.name}**: {h.total} run(s), success rate "
            f"{h.success_rate:.0%} ({h.succeeded} succeeded, "
            f"{h.failed} failed, {h.cancelled} cancelled, "
            f"{h.in_progress} in progress)"
        )
    if not health:
        lines.append("- No workflow runs recorded.")
    return "\n".join(lines) + "\n"
