from datetime import date

from planner.accounting import PushLedger

DAY = date(2026, 12, 2)


def _ledger(tmp_path):
    return PushLedger.load(tmp_path / "push-ledger.json")


def test_claims_on_returns_pushed_and_noop(tmp_path):
    ledger = _ledger(tmp_path)
    key1 = ledger.claim_push(
        week_id="2026-W49", day=DAY, day_kind="standard", slot_index=0,
        repo="saeedx4-contribution-engine",
    )
    ledger.record_push(key1, commits=1, pull_request=False)
    key2 = ledger.claim_push(
        week_id="2026-W49", day=DAY, day_kind="standard", slot_index=1,
        repo="saeedx4-contribution-engine",
    )
    ledger.record_noop(key2, reason="empty backlog")
    rows = ledger.claims_on(DAY)
    assert [r["key"] for r in rows] == sorted([key1, key2])
    assert {r["status"] for r in rows} == {"pushed", "noop"}
    assert ledger.claims_on(date(2026, 12, 3)) == []
    assert ledger.pushes_on(DAY) == 1
