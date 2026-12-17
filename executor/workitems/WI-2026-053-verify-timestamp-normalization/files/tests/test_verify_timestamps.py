from datetime import date, datetime, timedelta, timezone

from verify.verify import ExpectedItem, classify

DAY = date(2026, 1, 1)
NOW = datetime(2026, 1, 4, tzinfo=timezone.utc)  # 3 days later


def _item(happened_at):
    return ExpectedItem(item_id="x", day=DAY, happened_at=happened_at)


def test_naive_happened_at_read_as_utc():
    item = _item(datetime(2026, 1, 1))  # naive, 72h before NOW
    assert classify(item, {}, {DAY: 1}, NOW).state == "mismatch"


def test_naive_now_and_happened_at():
    item = _item(datetime(2026, 1, 3, 12))  # naive
    assert classify(item, {}, {DAY: 1}, datetime(2026, 1, 4)).state == "pending"


def test_offset_happened_at_converted():
    # 2026-01-02T03:00+03:00 is 2026-01-02T00:00Z: 48h before NOW.
    item = _item(datetime(2026, 1, 2, 3, tzinfo=timezone(timedelta(hours=3))))
    assert classify(item, {}, {DAY: 1}, NOW).state == "mismatch"


def test_future_item_stays_pending():
    item = _item(NOW + timedelta(hours=6))
    assert classify(item, {}, {DAY: 1}, NOW).state == "pending"


def test_observed_still_wins():
    item = _item(datetime(2026, 1, 1))  # naive and old, but observed
    assert classify(item, {DAY: 1}, {DAY: 1}, NOW).state == "observed"
