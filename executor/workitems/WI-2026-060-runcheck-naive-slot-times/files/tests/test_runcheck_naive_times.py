from datetime import datetime, timedelta, timezone

from verify.runcheck import prior_run_in_window

RUNS = [{"id": 1, "status": "completed",
         "created_at": "2026-01-01T12:30:00Z"}]


def test_naive_slot_and_now_read_as_utc():
    slot = datetime(2026, 1, 1, 12, 0)  # naive
    now = datetime(2026, 1, 1, 13, 0)  # naive
    assert prior_run_in_window(RUNS, slot, now, "2") is RUNS[0]


def test_mixed_naive_slot_aware_now():
    slot = datetime(2026, 1, 1, 12, 0)
    now = datetime(2026, 1, 1, 13, 0, tzinfo=timezone.utc)
    assert prior_run_in_window(RUNS, slot, now, "2") is RUNS[0]


def test_offset_slot_equivalent_to_utc():
    # 05:00 at UTC-7 is 12:00Z: same window as the naive-UTC reading.
    slot = datetime(2026, 1, 1, 5, 0, tzinfo=timezone(timedelta(hours=-7)))
    now = datetime(2026, 1, 1, 13, 0, tzinfo=timezone.utc)
    assert prior_run_in_window(RUNS, slot, now, "2") is RUNS[0]


def test_naive_window_still_excludes_early_run():
    slot = datetime(2026, 1, 1, 14, 0)  # run predates slot - EARLY
    now = datetime(2026, 1, 1, 15, 0)
    assert prior_run_in_window(RUNS, slot, now, "2") is None
