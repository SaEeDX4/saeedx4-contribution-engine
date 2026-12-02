from gh_health.digest import build_digest


def run(name, conclusion, status="completed"):
    return {"name": name, "status": status, "conclusion": conclusion,
            "created_at": "2026-01-01T00:00:00Z",
            "run_started_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:01:00Z"}


def test_digest_overall_and_per_workflow():
    runs = [run("ci", "success"), run("ci", "failure"), run("docs", "success")]
    text = build_digest(runs, "2026-W49")
    assert "# Workflow health digest — 2026-W49" in text
    assert "Overall: 3 run(s), 2 succeeded, 1 failed across 2 workflow(s)." in text
    assert "**ci**: 2 run(s), success rate 50%" in text
    assert "**docs**: 1 run(s), success rate 100%" in text


def test_digest_empty():
    text = build_digest([], "2026-W50")
    assert "Overall: 0 run(s)" in text
    assert "No workflow runs recorded." in text
