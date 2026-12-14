"""Success-rate trend for gh-health.

For each workflow, compares the success rate of the most recent
``window`` finished runs with the previous ``window`` finished runs
and reports the difference (recent minus previous). A workflow with
too little history in either half maps to None — no trend is claimed
from insufficient data. Pure functions; no network, no clock.
"""

from __future__ import annotations

from datetime import datetime, timezone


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


def _finished_outcomes(runs: list[dict]) -> list[bool]:
    finished = [
        run
        for run in runs
        if run.get("status") == "completed"
        and run.get("conclusion") in ("success", "failure")
    ]
    finished.sort(key=lambda r: _parse_ts(r.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc))
    return [run["conclusion"] == "success" for run in finished]


def _rate(outcomes: list[bool]) -> float:
    return sum(outcomes) / len(outcomes)


def success_trend(runs: list[dict], *, window: int = 5) -> dict[str, float | None]:
    """Per-workflow success-rate change, or None when data is short."""
    by_name: dict[str, list[dict]] = {}
    for run in runs:
        name = str(run.get("name") or run.get("workflow_id") or "unknown")
        by_name.setdefault(name, []).append(run)
    result: dict[str, float | None] = {}
    for name, group in by_name.items():
        outcomes = _finished_outcomes(group)
        if len(outcomes) < 2 * window:
            result[name] = None
            continue
        previous = _rate(outcomes[-2 * window : -window])
        recent = _rate(outcomes[-window:])
        result[name] = recent - previous
    return result


def trend_label(delta: float | None, *, epsilon: float = 0.05) -> str:
    """Human label for a success_trend delta.

    None (insufficient history) is "insufficient data"; deltas within
    +/-epsilon count as "flat" so noise is not reported as movement.
    """
    if delta is None:
        return "insufficient data"
    if delta > epsilon:
        return "improving"
    if delta < -epsilon:
        return "declining"
    return "flat"
