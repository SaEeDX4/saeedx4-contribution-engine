"""Summarize GitHub Actions workflow-run data into a health report.

Input is the JSON shape returned by the GitHub REST API endpoint
``GET /repos/{owner}/{repo}/actions/runs`` (a dict with ``workflow_runs``).
The functions here are pure: no network, no clock, fully testable.
"""

from __future__ import annotations

import json
import statistics
from collections import Counter
from dataclasses import asdict, dataclass
from datetime import datetime, timezone


@dataclass(frozen=True)
class WorkflowHealth:
    name: str
    total: int
    succeeded: int
    failed: int
    cancelled: int
    in_progress: int
    median_duration_seconds: float | None = None

    @property
    def success_rate(self) -> float:
        finished = self.succeeded + self.failed
        if finished == 0:
            return 1.0
        return self.succeeded / finished


def _parse_ts(value: object) -> datetime | None:
    if not isinstance(value, str):
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None
    # Naive timestamps are read as UTC (the API always sends Z) so
    # parsed values are always aware and mutually comparable.
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=timezone.utc)
    return parsed.astimezone(timezone.utc)


def _duration_seconds(run: dict) -> float | None:
    """Duration of a completed run from its API timestamps, if usable."""
    if run.get("status") != "completed":
        return None
    started = _parse_ts(run.get("run_started_at"))
    updated = _parse_ts(run.get("updated_at"))
    if started is None or updated is None or updated < started:
        return None
    return (updated - started).total_seconds()


def summarize_runs(runs: list[dict]) -> list[WorkflowHealth]:
    """Group raw workflow-run dicts by workflow name and count outcomes."""
    by_name: dict[str, Counter] = {}
    durations: dict[str, list[float]] = {}
    for run in runs:
        name = str(run.get("name") or run.get("workflow_id") or "unknown")
        counter = by_name.setdefault(name, Counter())
        counter["total"] += 1
        status = run.get("status")
        conclusion = run.get("conclusion")
        if status != "completed":
            counter["in_progress"] += 1
        elif conclusion == "success":
            counter["succeeded"] += 1
        elif conclusion == "cancelled":
            counter["cancelled"] += 1
        else:
            counter["failed"] += 1
        duration = _duration_seconds(run)
        if duration is not None:
            durations.setdefault(name, []).append(duration)
    return [
        WorkflowHealth(
            name=name,
            total=c["total"],
            succeeded=c["succeeded"],
            failed=c["failed"],
            cancelled=c["cancelled"],
            in_progress=c["in_progress"],
            median_duration_seconds=(
                statistics.median(durations[name]) if name in durations else None
            ),
        )
        for name, c in sorted(by_name.items())
    ]


def _md_cell(text: str) -> str:
    """Workflow name safe for a Markdown table cell: pipes escaped,
    line breaks flattened — a raw "|" would split the row into extra
    columns and a newline would break it across lines."""
    return (
        text.replace("\\", "\\\\")
        .replace("|", "\\|")
        .replace("\r", " ")
        .replace("\n", " ")
    )


def render_markdown(health: list[WorkflowHealth]) -> str:
    lines = [
        "# Workflow health report",
        "",
        "| Workflow | Runs | Success | Failed | Cancelled | Running | Success rate |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for h in health:
        lines.append(
            f"| {_md_cell(h.name)} | {h.total} | {h.succeeded} | {h.failed} | "
            f"{h.cancelled} | {h.in_progress} | {h.success_rate:.0%} |"
        )
    if not health:
        lines.append("| _(no runs)_ | 0 | 0 | 0 | 0 | 0 | — |")
    with_duration = [h for h in health if h.median_duration_seconds is not None]
    if with_duration:
        lines += [
            "",
            "## Median run duration",
            "",
            "| Workflow | Median duration |",
            "|---|---:|",
        ]
        for h in with_duration:
            lines.append(f"| {_md_cell(h.name)} | {h.median_duration_seconds:.0f}s |")
    return "\n".join(lines) + "\n"


def health_to_dict(health: list[WorkflowHealth]) -> dict:
    """Machine-readable shape of the health report (schema v1).

    ``{"schema_version": 1, "workflows": [{name, total, succeeded,
    failed, cancelled, in_progress, median_duration_seconds,
    success_rate}, ...]}`` — workflows sorted by name; ``success_rate``
    is a float in [0.0, 1.0]; ``median_duration_seconds`` is null when
    no completed run carried usable timestamps.
    """
    entries = []
    for h in health:
        entry = asdict(h)
        entry["success_rate"] = h.success_rate
        entries.append(entry)
    return {"schema_version": 1, "workflows": entries}


def render_json(health: list[WorkflowHealth]) -> str:
    """Render the health report as indented JSON (schema v1)."""
    return json.dumps(health_to_dict(health), indent=2) + "\n"


def render_csv(health: list[WorkflowHealth]) -> str:
    """Render the health report as CSV (header + one row per workflow)."""
    import csv
    import io

    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(
        [
            "workflow",
            "total",
            "succeeded",
            "failed",
            "cancelled",
            "in_progress",
            "success_rate",
            "median_duration_seconds",
        ]
    )
    for h in health:
        writer.writerow(
            [
                h.name,
                h.total,
                h.succeeded,
                h.failed,
                h.cancelled,
                h.in_progress,
                f"{h.success_rate:.4f}",
                "" if h.median_duration_seconds is None else f"{h.median_duration_seconds:.1f}",
            ]
        )
    return buffer.getvalue()


def duration_stats(runs: list[dict]) -> dict[str, dict]:
    """Per-workflow duration statistics over completed runs.

    Maps each workflow name to {"count", "mean_seconds",
    "median_seconds", "min_seconds", "p95_seconds", "max_seconds"}
    computed from the same usable
    timestamps summarize_runs uses for its median. Workflows with no
    completed run carrying usable timestamps are omitted.
    """
    durations: dict[str, list[float]] = {}
    for run in runs:
        duration = _duration_seconds(run)
        if duration is None:
            continue
        name = str(run.get("name") or run.get("workflow_id") or "unknown")
        durations.setdefault(name, []).append(duration)
    return {
        name: {
            "count": len(values),
            "mean_seconds": sum(values) / len(values),
            "median_seconds": statistics.median(values),
            "min_seconds": min(values),
            # p95: the bad-but-normal day, between the median and the
            # single worst run. Inclusive quantiles; one sample is
            # its own p95.
            "p95_seconds": (
                statistics.quantiles(values, n=20, method="inclusive")[18]
                if len(values) > 1
                else values[0]
            ),
            "max_seconds": max(values),
        }
        for name, values in sorted(durations.items())
    }
