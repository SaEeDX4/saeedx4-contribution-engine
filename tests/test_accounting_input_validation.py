from datetime import date, datetime

import pytest

from planner.accounting import PushLedger

DAY = date(2026, 12, 21)
REPO = "saeedx4-contribution-engine"


def _ledger(tmp_path):
    return PushLedger.load(tmp_path / "push-ledger.json")


def _claim(ledger, week_id="2026-W52", day=DAY):
    return ledger.claim_push(
        week_id=week_id, day=day, day_kind="single_push",
        slot_index=0, repo=REPO)


def test_claim_rejects_bad_week_id(tmp_path):
    ledger = _ledger(tmp_path)
    for bad in ("", "  ", "2026:W52", None):
        with pytest.raises(ValueError, match="week_id"):
            _claim(ledger, week_id=bad)


def test_claim_rejects_datetime_day(tmp_path):
    ledger = _ledger(tmp_path)
    with pytest.raises(ValueError, match="day must be a date"):
        _claim(ledger, day=datetime(2026, 12, 21, 9, 0))


def test_record_push_validates_commits(tmp_path):
    ledger = _ledger(tmp_path)
    key = _claim(ledger)
    for bad in (True, "2", 1.5, -1):
        with pytest.raises(ValueError, match="commits"):
            ledger.record_push(key, commits=bad, pull_request=False)
    ledger.record_push(key, commits=2, pull_request=False)
    assert ledger.metric("commit") == 2
    assert ledger.pushes_on(DAY) == 1


def test_record_noop_requires_reason(tmp_path):
    ledger = _ledger(tmp_path)
    key = _claim(ledger)
    for bad in ("", "  ", None):
        with pytest.raises(ValueError, match="reason"):
            ledger.record_noop(key, reason=bad)
    ledger.record_noop(key, reason="empty backlog")
    assert ledger.day_summary(DAY)["noop"] == 1
