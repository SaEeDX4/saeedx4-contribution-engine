from gh_health.report import duration_stats


def run(name, start_minute, end_minute, status="completed", conclusion="success"):
    return {"name": name, "status": status, "conclusion": conclusion,
            "created_at": "2026-01-01T00:00:00Z",
            "run_started_at": f"2026-01-01T00:{start_minute:02d}:00Z",
            "updated_at": f"2026-01-01T00:{end_minute:02d}:00Z"}


def test_duration_stats_values():
    runs = [run("ci", 0, 1), run("ci", 0, 3), run("docs", 0, 2)]
    stats = duration_stats(runs)
    assert stats["ci"] == {"count": 2, "mean_seconds": 120.0,
                           "median_seconds": 120.0, "min_seconds": 60.0,
                           "p95_seconds": 174.0, "max_seconds": 180.0}
    assert stats["docs"] == {"count": 1, "mean_seconds": 120.0,
                             "median_seconds": 120.0, "min_seconds": 120.0,
                             "p95_seconds": 120.0, "max_seconds": 120.0}


def test_duration_stats_skips_unusable():
    runs = [
        run("ci", 0, 1),
        run("ci", 0, 5, status="in_progress", conclusion=None),
        {"name": "docs", "status": "completed", "conclusion": "success"},
    ]
    assert list(duration_stats(runs)) == ["ci"]


def test_duration_stats_empty():
    assert duration_stats([]) == {}
