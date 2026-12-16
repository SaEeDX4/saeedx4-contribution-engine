"""Flaky-workflow detection for gh-health.

A workflow is *flaky* when its recent completed outcomes alternate
between success and failure often enough that the signal cannot be
trusted: with at least ``min_runs`` finished runs and at least
``min_transitions`` outcome changes, the workflow is reported.
Cancelled and still-running runs carry no outcome signal and are
ignored. Pure functions over GitHub run dicts; no network, no clock.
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


def outcome_sequence(runs: list[dict]) -> list[str]:
    """'S'/'F' outcomes of one workflow's runs, oldest first.

    Only completed runs with conclusion success/failure count.
    Runs whose timestamps cannot be parsed keep their input order
    relative to each other (stable sort with a minimal key).
    """
    finished = [
        run
        for run in runs
        if run.get("status") == "completed"
        and run.get("conclusion") in ("success", "failure")
    ]
    finished.sort(key=lambda r: _parse_ts(r.get("created_at")) or datetime.min.replace(tzinfo=timezone.utc))
    return ["S" if run["conclusion"] == "success" else "F" for run in finished]


def count_transitions(sequence: list[str]) -> int:
    """How many times the outcome changes along the sequence."""
    return sum(1 for a, b in zip(sequence, sequence[1:]) if a != b)


def is_flaky(
    runs: list[dict], *, min_runs: int = 4, min_transitions: int = 3
) -> bool:
    sequence = outcome_sequence(runs)
    if len(sequence) < min_runs:
        return False
    return count_transitions(sequence) >= min_transitions


def detect_flaky(runs: list[dict]) -> list[str]:
    """Sorted names of flaky workflows in a mixed run list."""
    by_name: dict[str, list[dict]] = {}
    for run in runs:
        name = str(run.get("name") or run.get("workflow_id") or "unknown")
        by_name.setdefault(name, []).append(run)
    return sorted(name for name, group in by_name.items() if is_flaky(group))


def flakiness_score(runs: list[dict]) -> float:
    """Fraction of adjacent outcome pairs that change, in [0.0, 1.0].

    0.0 means perfectly steady (or too little data to say anything);
    1.0 means every adjacent pair alternates.
    """
    sequence = outcome_sequence(runs)
    if len(sequence) < 2:
        return 0.0
    return count_transitions(sequence) / (len(sequence) - 1)


def flaky_scores(runs: list[dict]) -> dict[str, float]:
    """Per-workflow flakiness score for a mixed run list.

    Groups runs by workflow (the same grouping detect_flaky uses) and
    maps each workflow with at least two finished outcomes to its
    flakiness_score. Workflows with less data are omitted rather than
    scored 0.0, which would claim a steadiness we cannot know.
    """
    by_name: dict[str, list[dict]] = {}
    for run in runs:
        name = str(run.get("name") or run.get("workflow_id") or "unknown")
        by_name.setdefault(name, []).append(run)
    scores: dict[str, float] = {}
    for name in sorted(by_name):
        group = by_name[name]
        if len(outcome_sequence(group)) >= 2:
            scores[name] = flakiness_score(group)
    return scores


def failure_streaks(runs: list[dict]) -> dict[str, int]:
    """Current consecutive-failure streak per workflow.

    Counts trailing failures in each workflow's outcome sequence:
    0 when the latest finished run succeeded, N when the last N
    finished runs all failed. Workflows with no finished outcome
    are omitted — no streak is claimed from no data. This is the
    complement of flakiness: alternating outcomes score high there
    and 0-1 here, while a hard-broken workflow streaks here.
    """
    by_name: dict[str, list[dict]] = {}
    for run in runs:
        name = str(run.get("name") or run.get("workflow_id") or "unknown")
        by_name.setdefault(name, []).append(run)
    streaks: dict[str, int] = {}
    for name in sorted(by_name):
        sequence = outcome_sequence(by_name[name])
        if not sequence:
            continue
        streak = 0
        for outcome in reversed(sequence):
            if outcome != "F":
                break
            streak += 1
        streaks[name] = streak
    return streaks
