"""Unit tests for the production executor's decision step."""

from __future__ import annotations

import json
from datetime import date, datetime, time, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from executor.run_executor import decide
from planner.weekly import plan_week, week_monday

TZ = ZoneInfo("America/Vancouver")
MONDAY = date(2026, 11, 30)  # W49


def _fixed_rng():
    """Deterministic rng (sample/randint/randrange) for plan drawing."""
    import random

    return random.Random(20261130)


def _root(tmp_path: Path, *, active_from: date | None = MONDAY) -> Path:
    plan = plan_week(MONDAY, rng=_fixed_rng())
    weeks = tmp_path / "ledger" / "weeks"
    weeks.mkdir(parents=True)
    (weeks / "week-2026-W49.json").write_text(json.dumps(plan.to_dict(), indent=2))
    if active_from is not None:
        (tmp_path / "PRODUCTION_ACTIVE").write_text(
            f"effective: {active_from.isoformat()}\n"
        )
    return tmp_path


def _at(day: date, hour: int) -> datetime:
    return datetime.combine(day, time(hour, 0), tzinfo=TZ)


def test_paused_wins_over_everything(tmp_path):
    root = _root(tmp_path)
    (root / "AUTOMATION_PAUSED").write_text("")
    action, _ = decide(root, _at(MONDAY, 12))
    assert action == "paused"


def test_not_active_before_effective_date(tmp_path):
    root = _root(tmp_path, active_from=date(2026, 12, 1))
    action, payload = decide(root, _at(MONDAY, 12))
    assert action == "not_active"
    assert payload == date(2026, 12, 1)


def test_not_active_without_marker(tmp_path):
    root = _root(tmp_path, active_from=None)
    action, _ = decide(root, _at(MONDAY, 12))
    assert action == "not_active"


def test_no_due_slot_before_first_slot(tmp_path):
    root = _root(tmp_path)
    plan = plan_week(MONDAY, rng=_fixed_rng())
    first = min(
        (d.push_times or d.opportunity_times)[0] for d in plan.days if d.day == MONDAY
    )
    action, _ = decide(root, first - timedelta(minutes=1))
    assert action == "no_due_slot"


def test_execute_at_due_slot(tmp_path):
    root = _root(tmp_path)
    plan = plan_week(MONDAY, rng=_fixed_rng())
    monday_plan = next(d for d in plan.days if d.day == MONDAY)
    first_slot = (monday_plan.push_times or monday_plan.opportunity_times)[0]
    action, payload = decide(root, first_slot + timedelta(minutes=1))
    assert action == "execute"
    day_plan, slot_index, slot_time = payload
    assert slot_index == 0
    assert slot_time == first_slot


def test_week_monday_anchor():
    assert week_monday(date(2026, 12, 6)) == MONDAY  # Sunday belongs to W49
