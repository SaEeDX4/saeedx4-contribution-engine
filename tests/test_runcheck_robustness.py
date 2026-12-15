from datetime import datetime, timezone

from verify.runcheck import prior_run_in_window


def utc(y, m, d, hh, mm):
    return datetime(y, m, d, hh, mm, tzinfo=timezone.utc)


SLOT = utc(2026, 11, 19, 15, 7)
NOW = utc(2026, 11, 19, 16, 7)


def test_malformed_entries_skipped_not_fatal():
    runs = [
        {"id": 1, "status": "completed"},  # no created_at
        {"id": 2, "status": "completed", "created_at": "not-a-date"},
        {"id": 3, "status": "completed", "created_at": None},
        "not-a-dict",
        {"id": 42, "status": "completed",
         "created_at": "2026-11-19T15:08:00Z"},
    ]
    found = prior_run_in_window(runs, SLOT, NOW, "99")
    assert found["id"] == 42


def test_only_malformed_entries_means_no_evidence():
    runs = [{"id": 1, "status": "completed", "created_at": "garbage"}]
    assert prior_run_in_window(runs, SLOT, NOW, "99") is None


def test_naive_created_at_read_as_utc():
    runs = [{"id": 42, "status": "completed",
             "created_at": "2026-11-19T15:08:00"}]
    found = prior_run_in_window(runs, SLOT, NOW, "99")
    assert found["id"] == 42
