from gh_health.report import duration_stats


def run(seconds, name="ci"):
    return {"name": name, "status": "completed", "conclusion": "success",
            "created_at": "2026-01-01T00:00:00Z",
            "run_started_at": "2026-01-01T00:00:00Z",
            "updated_at": f"2026-01-01T00:{seconds // 60:02d}:{seconds % 60:02d}Z"}


def test_duration_stats_min_and_p95():
    stats = duration_stats([run(10 * i) for i in range(1, 11)])["ci"]
    assert stats["count"] == 10
    assert stats["min_seconds"] == 10.0
    assert stats["median_seconds"] == 55.0
    assert stats["p95_seconds"] == 95.5
    assert stats["max_seconds"] == 100.0


def test_duration_stats_single_run_p95_is_itself():
    stats = duration_stats([run(42)])["ci"]
    assert stats["min_seconds"] == stats["p95_seconds"] == 42.0


def test_duration_stats_no_usable_runs_omitted():
    runs = [{"name": "ci", "status": "in_progress", "conclusion": None}]
    assert duration_stats(runs) == {}


def test_duration_stats_per_workflow():
    stats = duration_stats([run(60), run(120, name="docs")])
    assert stats["ci"]["p95_seconds"] == 60.0
    assert stats["docs"]["min_seconds"] == 120.0
