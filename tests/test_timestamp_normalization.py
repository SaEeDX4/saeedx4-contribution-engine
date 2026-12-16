from gh_health.flaky import outcome_sequence
from gh_health.report import duration_stats
from gh_health.trend import success_trend


def run(conclusion, created_at, **extra):
    base = {"name": "ci", "status": "completed", "conclusion": conclusion,
            "created_at": created_at}
    base.update(extra)
    return base


def test_outcome_sequence_mixed_timestamps():
    runs = [
        run("failure", "2026-01-02T00:00:00Z"),      # aware
        run("success", "2026-01-01T00:00:00"),       # naive, read as UTC
        run("failure", "not-a-date"),                 # unparseable, sorts first
    ]
    assert outcome_sequence(runs) == ["F", "S", "F"]


def test_success_trend_mixed_timestamps():
    runs = [
        run("success", "2026-01-01T00:00:00"),
        run("failure", "2026-01-02T00:00:00Z"),
    ]
    assert success_trend(runs, window=1)["ci"] == -1.0


def test_duration_stats_mixed_timestamps():
    runs = [run(
        "success", "2026-01-01T00:00:00Z",
        run_started_at="2026-01-01T00:00:00",        # naive
        updated_at="2026-01-01T00:02:00Z",            # aware
    )]
    assert duration_stats(runs)["ci"]["median_seconds"] == 120.0


def test_duration_stats_offset_timestamps():
    runs = [run(
        "success", "2026-01-01T00:00:00Z",
        run_started_at="2026-01-01T03:00:00+03:00",
        updated_at="2026-01-01T00:01:00Z",
    )]
    assert duration_stats(runs)["ci"]["median_seconds"] == 60.0
