import random
from dataclasses import replace
from datetime import date, datetime, time

from planner.weekly import KIND_THREE, plan_week, validate_plan

MONDAY = date(2026, 11, 30)


def _plan_with_push_times(push_times):
    plan = plan_week(MONDAY, rng=random.Random(7))
    days = list(plan.days)
    idx = next(i for i, d in enumerate(days) if d.kind == KIND_THREE)
    days[idx] = replace(days[idx], push_times=push_times(days[idx]))
    return replace(plan, days=tuple(days))


def test_mixed_naive_aware_push_times_reported_not_raised():
    def mix(day):
        naive = datetime.combine(day.day, time(8, 0))  # no tzinfo
        return (naive,) + day.push_times[1:]

    problems = validate_plan(_plan_with_push_times(mix))
    assert any("timezone-naive" in p for p in problems)


def test_all_naive_push_times_reported_not_raised():
    def strip(day):
        return tuple(t.replace(tzinfo=None) for t in day.push_times)

    problems = validate_plan(_plan_with_push_times(strip))
    assert sum("timezone-naive" in p for p in problems) == 3


def test_aware_separation_still_checked():
    def cluster(day):
        first = day.push_times[0]
        return (first, first, day.push_times[2])

    problems = validate_plan(_plan_with_push_times(cluster))
    assert any("under 2h apart" in p for p in problems)


def test_generated_plan_still_valid():
    assert validate_plan(plan_week(MONDAY, rng=random.Random(7))) == []
