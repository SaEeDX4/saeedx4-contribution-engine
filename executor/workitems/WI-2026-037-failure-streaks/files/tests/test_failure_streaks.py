from gh_health.digest import build_digest
from gh_health.flaky import failure_streaks


def run(name, conclusion, day):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z",
            "run_started_at": f"2026-01-{day:02d}T00:00:00Z",
            "updated_at": f"2026-01-{day:02d}T00:01:00Z"}


def test_failure_streaks_counts_trailing_failures():
    runs = [run("ci", c, i + 1) for i, c in enumerate(
        ["success", "failure", "failure", "failure"])]
    runs += [run("docs", "failure", 1), run("docs", "success", 2)]
    assert failure_streaks(runs) == {"ci": 3, "docs": 0}


def test_failure_streaks_omits_no_outcome():
    runs = [{"name": "ci", "status": "in_progress", "conclusion": None}]
    assert failure_streaks(runs) == {}
    assert failure_streaks([]) == {}


def test_digest_streak_section():
    runs = [run("ci", c, i + 1) for i, c in enumerate(
        ["success", "failure", "failure"])]
    runs += [run("docs", "success", 1)]
    text = build_digest(runs, "2026-W50")
    assert "## Current failure streaks" in text
    assert "- ci: 2 consecutive failure(s)" in text
    section = text.split("## Current failure streaks")[1].split("##")[0]
    assert "- docs:" not in section


def test_digest_streak_section_none():
    text = build_digest([run("ci", "success", 1)], "2026-W50")
    section = text.split("## Current failure streaks")[1].split("##")[0]
    assert "None." in section
