from datetime import date

import pytest

from planner.accounting import CapExceeded, PushLedger

DAY = date(2026, 12, 18)  # a Friday; kind is passed explicitly
REPO = "saeedx4-contribution-engine"


def _ledger(tmp_path):
    return PushLedger.load(tmp_path / "push-ledger.json")


def _claim(ledger, slot, kind="single_push"):
    return ledger.claim_push(
        week_id="2026-W51", day=DAY, day_kind=kind,
        slot_index=slot, repo=REPO)


def test_claim_reserves_cap_before_push_recorded(tmp_path):
    ledger = _ledger(tmp_path)
    _claim(ledger, 0)
    # Nothing pushed yet, but the single-push cap is already reserved.
    with pytest.raises(CapExceeded):
        _claim(ledger, 1)


def test_noop_releases_reservation(tmp_path):
    ledger = _ledger(tmp_path)
    key = _claim(ledger, 0)
    ledger.record_noop(key, reason="empty backlog")
    assert _claim(ledger, 1)  # later slot may still claim the day


def test_record_push_after_noop_refused(tmp_path):
    ledger = _ledger(tmp_path)
    key = _claim(ledger, 0)
    ledger.record_noop(key, reason="empty backlog")
    with pytest.raises(ValueError, match="no-op"):
        ledger.record_push(key, commits=1, pull_request=False)
    assert ledger.pushes_on(DAY) == 0
    assert ledger.metric("push") == 0


def test_three_push_claims_block_fourth(tmp_path):
    ledger = _ledger(tmp_path)
    for slot in range(3):
        _claim(ledger, slot, kind="three_push")
    with pytest.raises(CapExceeded):
        _claim(ledger, 3, kind="three_push")


def test_standard_day_claims_uncapped(tmp_path):
    ledger = _ledger(tmp_path)
    for slot in range(5):
        _claim(ledger, slot, kind="standard")
    assert ledger.day_summary(DAY)["claimed"] == 5
