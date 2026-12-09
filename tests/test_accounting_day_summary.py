from datetime import date

from planner.accounting import PushLedger

DAY = date(2026, 12, 2)
REPO = "saeedx4-contribution-engine"


def _ledger(tmp_path):
    return PushLedger.load(tmp_path / "push-ledger.json")


def test_day_summary_counts_statuses(tmp_path):
    ledger = _ledger(tmp_path)
    key1 = ledger.claim_push(
        week_id="2026-W49", day=DAY, day_kind="standard", slot_index=0, repo=REPO)
    ledger.record_push(key1, commits=1, pull_request=False)
    key2 = ledger.claim_push(
        week_id="2026-W49", day=DAY, day_kind="standard", slot_index=1, repo=REPO)
    ledger.record_noop(key2, reason="empty backlog")
    ledger.claim_push(
        week_id="2026-W49", day=DAY, day_kind="standard", slot_index=2, repo=REPO)
    assert ledger.day_summary(DAY) == {
        "date": "2026-12-02", "pushed": 1, "noop": 1, "claimed": 1,
        "repos": [REPO],
    }


def test_day_summary_empty_day(tmp_path):
    ledger = _ledger(tmp_path)
    assert ledger.day_summary(DAY) == {
        "date": "2026-12-02", "pushed": 0, "noop": 0, "claimed": 0, "repos": [],
    }


def test_day_summary_ignores_other_days(tmp_path):
    ledger = _ledger(tmp_path)
    key = ledger.claim_push(
        week_id="2026-W49", day=date(2026, 12, 3), day_kind="standard",
        slot_index=0, repo=REPO)
    ledger.record_push(key, commits=2, pull_request=False)
    assert ledger.day_summary(DAY)["pushed"] == 0
