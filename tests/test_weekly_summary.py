from datetime import date, datetime, timezone

from planner.weekly import KIND_SINGLE, KIND_STANDARD, KIND_THREE, WeekDayPlan, WeekPlan, summarize_plan


def _day(day, kind, pushes=0, opps=0):
    ts = [datetime(2026, 11, 30, 8, tzinfo=timezone.utc)] * pushes
    os_ = [datetime(2026, 11, 30, 9, tzinfo=timezone.utc)] * opps
    return WeekDayPlan(day=day, kind=kind, push_times=tuple(ts), opportunity_times=tuple(os_))


def test_summarize_plan_counts():
    monday = date(2026, 11, 30)
    days = [
        _day(date(2026, 11, 30), KIND_STANDARD, opps=7),
        _day(date(2026, 12, 1), KIND_THREE, pushes=3),
        _day(date(2026, 12, 2), KIND_STANDARD, opps=6),
        _day(date(2026, 12, 3), KIND_SINGLE, pushes=1),
        _day(date(2026, 12, 4), KIND_STANDARD, opps=5),
        _day(date(2026, 12, 5), KIND_STANDARD, opps=5),
        _day(date(2026, 12, 6), KIND_STANDARD, opps=10),
    ]
    summary = summarize_plan(WeekPlan(monday=monday, days=tuple(days)))
    assert summary["week_id"] == "2026-W49"
    assert summary["days_by_kind"] == {"standard": 5, "three_push": 1, "single_push": 1}
    assert summary["planned_pushes"] == 4
    assert summary["opportunities"] == 33
    assert summary["single_push_day"] == "2026-12-03"
    assert summary["three_push_day"] == "2026-12-01"
