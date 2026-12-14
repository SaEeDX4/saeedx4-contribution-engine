import random
from dataclasses import replace
from datetime import date, datetime, time, timedelta

from planner.weekly import KIND_STANDARD, plan_week, validate_plan

MONDAY = date(2026, 11, 30)


def _plan():
    return plan_week(MONDAY, rng=random.Random(7))


def _with_day(plan, index, **changes):
    days = list(plan.days)
    days[index] = replace(days[index], **changes)
    return replace(plan, days=tuple(days))


def _standard_index(plan):
    return next(i for i, d in enumerate(plan.days) if d.kind == KIND_STANDARD)


def test_generated_plan_still_valid():
    assert validate_plan(_plan()) == []


def test_unknown_day_kind_flagged():
    plan = _plan()
    idx = _standard_index(plan)
    broken = _with_day(plan, idx, kind="bogus", opportunity_times=())
    assert any("unknown day kind" in p for p in validate_plan(broken))


def test_timezone_naive_slot_flagged():
    plan = _plan()
    idx = _standard_index(plan)
    day = plan.days[idx]
    naive = datetime.combine(day.day, time(8, 0))  # no tzinfo
    opps = (naive,) + day.opportunity_times[1:]
    broken = _with_day(plan, idx, opportunity_times=opps)
    assert any("timezone-naive" in p for p in validate_plan(broken))


def test_non_monday_monday_flagged():
    plan = _plan()
    shifted = replace(
        plan,
        monday=MONDAY + timedelta(days=1),
        days=tuple(
            replace(d, day=d.day + timedelta(days=1)) for d in plan.days
        ),
    )
    assert any("not a Monday" in p for p in validate_plan(shifted))
