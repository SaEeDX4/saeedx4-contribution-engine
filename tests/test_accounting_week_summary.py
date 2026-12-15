from datetime import date, timedelta

import pytest

from planner.accounting import PushLedger

MONDAY = date(2026, 11, 30)  # 2026-W49
REPO = "saeedx4-contribution-engine"


def _ledger(tmp_path):
    return PushLedger.load(tmp_path / "push-ledger.json")


def test_week_summary_totals_across_days(tmp_path):
    ledger = _ledger(tmp_path)
    key = ledger.claim_push(
        week_id="2026-W49", day=MONDAY, day_kind="standard",
        slot_index=0, repo=REPO)
    ledger.record_push(key, commits=1, pull_request=False)
    sunday = MONDAY + timedelta(days=6)
    key = ledger.claim_push(
        week_id="2026-W49", day=sunday, day_kind="single_push",
        slot_index=0, repo=REPO)
    ledger.record_noop(key, reason="empty backlog")
    summary = ledger.week_summary(MONDAY)
    assert summary["week_id"] == "2026-W49"
    assert summary["monday"] == "2026-11-30"
    assert len(summary["days"]) == 7
    assert summary["days"][0]["date"] == "2026-11-30"
    assert summary["days"][6]["date"] == "2026-12-06"
    assert summary["pushed"] == 1
    assert summary["noop"] == 1
    assert summary["claimed"] == 0


def test_week_summary_empty_week(tmp_path):
    summary = _ledger(tmp_path).week_summary(MONDAY)
    assert summary["pushed"] == summary["noop"] == summary["claimed"] == 0
    assert all(d["repos"] == [] for d in summary["days"])


def test_week_summary_rejects_non_monday(tmp_path):
    with pytest.raises(ValueError):
        _ledger(tmp_path).week_summary(date(2026, 12, 1))
