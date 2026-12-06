import random
from datetime import date, timedelta

from planner.weekly import KIND_SINGLE, WeekDayPlan, WeekPlan, plan_week, validate_plan


def test_generated_plan_is_valid():
    plan = plan_week(date(2026, 11, 30), rng=random.Random(7))
    assert validate_plan(plan) == []


def test_detects_missing_day():
    plan = plan_week(date(2026, 11, 30), rng=random.Random(7))
    broken = WeekPlan(monday=plan.monday, days=plan.days[:6])
    assert any("6 days" in p for p in validate_plan(broken))


def test_detects_wrong_single_count():
    plan = plan_week(date(2026, 11, 30), rng=random.Random(7))
    days = list(plan.days)
    single_idx = next(i for i, d in enumerate(days) if d.kind == KIND_SINGLE)
    other = next(i for i, d in enumerate(days) if d.kind != KIND_SINGLE)
    days[other] = WeekDayPlan(
        day=days[other].day, kind=KIND_SINGLE,
        push_times=days[single_idx].push_times, opportunity_times=(),
    )
    broken = WeekPlan(monday=plan.monday, days=tuple(days))
    assert any("single-push" in p for p in validate_plan(broken))
