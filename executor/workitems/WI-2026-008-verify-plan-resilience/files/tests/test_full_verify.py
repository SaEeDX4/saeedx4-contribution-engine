

def test_gh_json_surfaces_stderr_after_retries(monkeypatch):
    import subprocess as sp

    from verify import full_verify

    calls = {"n": 0}

    def fake_run(cmd, capture_output, text):
        calls["n"] += 1
        return sp.CompletedProcess(cmd, 1, stdout="", stderr="HTTP 502: boom")

    monkeypatch.setattr(full_verify.subprocess, "run", fake_run)
    monkeypatch.setattr("time.sleep", lambda s: None)
    try:
        full_verify.gh_json(["graphql", "-f", "query=x"], retries=2)
        raise AssertionError("expected GhError")
    except full_verify.GhError as exc:
        assert "HTTP 502: boom" in str(exc)
    assert calls["n"] == 3  # initial + 2 retries


def test_gh_json_retries_then_succeeds(monkeypatch):
    import subprocess as sp

    from verify import full_verify

    calls = {"n": 0}

    def fake_run(cmd, capture_output, text):
        calls["n"] += 1
        if calls["n"] < 2:
            return sp.CompletedProcess(cmd, 1, stdout="", stderr="transient")
        return sp.CompletedProcess(cmd, 0, stdout='{"ok": true}', stderr="")

    monkeypatch.setattr(full_verify.subprocess, "run", fake_run)
    monkeypatch.setattr("time.sleep", lambda s: None)
    assert full_verify.gh_json(["graphql"], retries=2) == {"ok": True}
    assert calls["n"] == 2


def test_graphql_query_braces_balanced():
    # Regression (2026-11-22): the query shipped with 6 '{' and 5 '}',
    # so GitHub rejected every call with "Expected NAME, actual: (none)
    # at [1, 160]" — the failures on Nov 21-22 were a deterministic
    # syntax error in our own query, not a transient GitHub problem.
    from verify.full_verify import GRAPHQL

    assert GRAPHQL.count("{") == GRAPHQL.count("}")
    assert GRAPHQL.rstrip().endswith("}")


def test_weekly_compliance_reads_stored_plan(tmp_path):
    """Regression (2026-11-30): the stored plan JSON keys each day with
    "date" (WeekPlan.to_dict), not "day" — weekly_compliance crashed
    with KeyError: 'day' on the first production day, the first time a
    plan file existed in the repo."""
    import json
    from datetime import date as _date

    from verify import full_verify

    weeks = tmp_path / "ledger" / "weeks"
    weeks.mkdir(parents=True)
    plan = {
        "week_id": "2026-W49",
        "monday": "2026-11-30",
        "timezone": "America/Vancouver",
        "days": [
            {"date": "2026-11-30", "kind": "standard",
             "push_times": [], "opportunity_times": ["2026-11-30T03:31:00-07:00"]},
            {"date": "2026-12-01", "kind": "three_push",
             "push_times": ["2026-12-01T08:44:00-07:00"], "opportunity_times": []},
        ],
    }
    (weeks / "week-2026-W49.json").write_text(json.dumps(plan))
    result = full_verify.weekly_compliance(tmp_path, _date(2026, 11, 30))
    assert result["stored"] is True
    assert result["today"]["date"] == "2026-11-30"
    assert result["today"]["kind"] == "standard"


def test_load_expected_accepts_executor_format(tmp_path):
    """Regression (2026-11-30): production expected.jsonl rows are
    written by the executor as {"date", "repo", "kind", "ref", "slot",
    "work_item"}; load_expected must not require id/expected_at."""
    import json
    from datetime import date as _date

    from verify import full_verify

    ledger = tmp_path / "ledger"
    ledger.mkdir(parents=True)
    row = {
        "date": "2026-11-30", "repo": "saeedx4-contribution-engine",
        "kind": "commit", "ref": "WI-2026-001",
        "slot": "2026-W49:2026-11-30:push:1", "work_item": "WI-2026-001",
    }
    (ledger / "expected.jsonl").write_text(json.dumps(row) + "\n")
    items = full_verify.load_expected(tmp_path)
    assert len(items) == 1
    assert items[0].day == _date(2026, 11, 30)
    assert items[0].item_id == "2026-W49:2026-11-30:push:1"


def test_weekly_compliance_skips_malformed_day_entries(tmp_path):
    """Follow-up to the 2026-11-30 fix: a stored plan entry without a
    "date" key must be skipped, never crash the verification."""
    import json
    from datetime import date as _date

    from verify import full_verify

    weeks = tmp_path / "ledger" / "weeks"
    weeks.mkdir(parents=True)
    plan = {
        "week_id": "2026-W49",
        "monday": "2026-11-30",
        "timezone": "America/Vancouver",
        "days": [
            {"kind": "standard"},
            {"date": "2026-11-30", "kind": "standard",
             "push_times": [], "opportunity_times": []},
        ],
    }
    (weeks / "week-2026-W49.json").write_text(json.dumps(plan))
    result = full_verify.weekly_compliance(tmp_path, _date(2026, 11, 30))
    assert result["stored"] is True
    assert result["today"]["date"] == "2026-11-30"


def test_weekly_compliance_today_absent(tmp_path):
    import json
    from datetime import date as _date

    from verify import full_verify

    weeks = tmp_path / "ledger" / "weeks"
    weeks.mkdir(parents=True)
    plan = {"week_id": "2026-W49", "monday": "2026-11-30",
            "timezone": "America/Vancouver",
            "days": [{"date": "2026-12-01", "kind": "three_push",
                      "push_times": [], "opportunity_times": []}]}
    (weeks / "week-2026-W49.json").write_text(json.dumps(plan))
    result = full_verify.weekly_compliance(tmp_path, _date(2026, 11, 30))
    assert result["stored"] is True
    assert result["today"] is None
