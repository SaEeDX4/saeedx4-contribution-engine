"""Weekly health digest generator for gh-health.

Builds a compact Markdown digest from raw workflow-run dicts: one
overall line plus one line per workflow with totals and success rate.
Pure: the caller supplies the runs and the label; no clock is read.
"""

from __future__ import annotations

from .flaky import detect_flaky, failure_streaks
from .report import summarize_runs
from .trend import success_trend, trend_label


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
    flaky = detect_flaky(runs)
    lines += ["", "## Flaky workflows", ""]
    if flaky:
        for name in flaky:
            lines.append(f"- {name}")
    else:
        lines.append("None detected.")
    trends = success_trend(runs)
    lines += ["", "## Success-rate trend", ""]
    if trends:
        for name in sorted(trends):
            lines.append(f"- {name}: {trend_label(trends[name])}")
    else:
        lines.append("No workflow runs recorded.")
    streaks = {n: s for n, s in failure_streaks(runs).items() if s >= 2}
    lines += ["", "## Current failure streaks", ""]
    if streaks:
        for name in sorted(streaks, key=lambda n: (-streaks[n], n)):
            lines.append(f"- {name}: {streaks[name]} consecutive failure(s)")
    else:
        lines.append("None.")
    slowest = sorted(
        (h for h in health if h.median_duration_seconds is not None),
        key=lambda h: h.median_duration_seconds,
        reverse=True,
    )[:3]
    lines += ["", "## Slowest workflows", ""]
    if slowest:
        for h in slowest:
            lines.append(f"- {h.name}: median {h.median_duration_seconds:.0f}s")
    else:
        lines.append("No duration data.")
    return "\n".join(lines) + "\n"
