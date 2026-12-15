import random
from dataclasses import replace
from datetime import date, datetime, time, timedelta

from planner.weekly import KIND_STANDARD, TZ, plan_week, validate_plan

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


def test_opportunities_too_close_flagged():
    plan = _plan()
    idx = _standard_index(plan)
    day = plan.days[idx].day
    base = datetime.combine(day, time(8, 0), tzinfo=TZ)
    opps = (base, base + timedelta(minutes=30), base + timedelta(hours=4))
    broken = _with_day(plan, idx, opportunity_times=opps)
    assert any("90 minutes" in p for p in validate_plan(broken))


def test_opportunities_exactly_90_minutes_ok():
    plan = _plan()
    idx = _standard_index(plan)
    day = plan.days[idx].day
    base = datetime.combine(day, time(8, 0), tzinfo=TZ)
    opps = (base, base + timedelta(minutes=90), base + timedelta(hours=4))
    assert validate_plan(_with_day(plan, idx, opportunity_times=opps)) == []


def test_slot_on_wrong_day_flagged():
    plan = _plan()
    idx = _standard_index(plan)
    day = plan.days[idx].day
    base = datetime.combine(day + timedelta(days=1), time(8, 0), tzinfo=TZ)
    opps = (base, base + timedelta(hours=2), base + timedelta(hours=4))
    broken = _with_day(plan, idx, opportunity_times=opps)
    assert any("not on that day" in p for p in validate_plan(broken))
