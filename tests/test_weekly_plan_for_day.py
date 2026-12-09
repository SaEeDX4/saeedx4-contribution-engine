import random
from datetime import date, timedelta

from planner.weekly import plan_for_day, plan_week

MONDAY = date(2026, 11, 30)


def test_plan_for_day_finds_every_day():
    plan = plan_week(MONDAY, rng=random.Random(7))
    for offset in range(7):
        day = MONDAY + timedelta(days=offset)
        entry = plan_for_day(plan, day)
        assert entry is not None
        assert entry.day == day
        assert entry is plan.days[offset]


def test_plan_for_day_outside_week():
    plan = plan_week(MONDAY, rng=random.Random(7))
    assert plan_for_day(plan, MONDAY - timedelta(days=1)) is None
    assert plan_for_day(plan, MONDAY + timedelta(days=7)) is None
