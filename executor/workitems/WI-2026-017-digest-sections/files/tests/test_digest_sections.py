from gh_health.digest import build_digest


def run(name, conclusion, day):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z",
            "run_started_at": f"2026-01-{day:02d}T00:00:00Z",
            "updated_at": f"2026-01-{day:02d}T00:01:00Z"}


def test_digest_includes_flaky_and_trend_sections():
    runs = [run("ci", c, i + 1) for i, c in enumerate(
        ["success", "failure", "success", "failure"])]
    text = build_digest(runs, "2026-W50")
    assert "## Flaky workflows" in text
    assert "- ci" in text
    assert "## Success-rate trend" in text
    assert "- ci: insufficient data" in text


def test_digest_empty_still_has_sections():
    text = build_digest([], "2026-W50")
    assert "## Flaky workflows" in text
    assert "None detected." in text
