from datetime import date

import pytest

from planner.accounting import PushLedger

DAY = date(2026, 12, 19)
REPO = "saeedx4-contribution-engine"


def _ledger(tmp_path):
    return PushLedger.load(tmp_path / "push-ledger.json")


def _claim(ledger, slot=0, kind="standard"):
    return ledger.claim_push(
        week_id="2026-W51", day=DAY, day_kind=kind,
        slot_index=slot, repo=REPO)


def test_record_noop_after_push_refused(tmp_path):
    ledger = _ledger(tmp_path)
    key = _claim(ledger)
    ledger.record_push(key, commits=1, pull_request=False)
    with pytest.raises(ValueError, match="already pushed"):
        ledger.record_noop(key, reason="empty backlog")
    assert ledger.pushes_on(DAY) == 1


def test_record_noop_retry_still_idempotent(tmp_path):
    ledger = _ledger(tmp_path)
    key = _claim(ledger)
    ledger.record_noop(key, reason="empty backlog")
    ledger.record_noop(key, reason="empty backlog")  # retry: no raise
    assert ledger.day_summary(DAY)["noop"] == 1


def test_claim_rejects_bad_slot_index(tmp_path):
    ledger = _ledger(tmp_path)
    for bad in (-1, True, "0", 1.5):
        with pytest.raises(ValueError, match="slot_index"):
            _claim(ledger, slot=bad)


def test_record_contribution_validates_repo_and_ref(tmp_path):
    ledger = _ledger(tmp_path)
    with pytest.raises(ValueError, match="not authorized"):
        ledger.record_contribution(day=DAY, repo="someone/else", ref="abc")
    with pytest.raises(ValueError, match="ref"):
        ledger.record_contribution(day=DAY, repo=REPO, ref="  ")
    ledger.record_contribution(day=DAY, repo=REPO, ref="abc123")
    assert ledger.metric("contribution") == 1
