"""Tests for median run duration in the health report (B-001)."""

from __future__ import annotations

from gh_health.report import render_markdown, summarize_runs


def _timed(name, started, updated, conclusion="success"):
    return {
        "name": name,
        "status": "completed",
        "conclusion": conclusion,
        "run_started_at": started,
        "updated_at": updated,
    }


def test_empty_input_has_no_median():
    health = summarize_runs([])
    assert health == []
    assert "Median run duration" not in render_markdown(health)


def test_single_run_median_is_its_duration():
    runs = [_timed("CI", "2026-01-01T00:00:00Z", "2026-01-01T00:02:00Z")]
    (ci,) = summarize_runs(runs)
    assert ci.median_duration_seconds == 120.0


def test_multi_run_median():
    runs = [
        _timed("CI", "2026-01-01T00:00:00Z", "2026-01-01T00:01:00Z"),  # 60s
        _timed("CI", "2026-01-01T01:00:00Z", "2026-01-01T01:03:00Z"),  # 180s
        _timed("CI", "2026-01-01T02:00:00Z", "2026-01-01T02:02:00Z"),  # 120s
    ]
    (ci,) = summarize_runs(runs)
    assert ci.median_duration_seconds == 120.0


def test_runs_without_timestamps_are_ignored():
    runs = [
        {"name": "CI", "status": "completed", "conclusion": "success"},
        _timed("CI", "2026-01-01T00:00:00Z", "2026-01-01T00:01:30Z"),
    ]
    (ci,) = summarize_runs(runs)
    assert ci.total == 2
    assert ci.median_duration_seconds == 90.0


def test_in_progress_runs_have_no_duration():
    runs = [
        {
            "name": "CI",
            "status": "in_progress",
            "conclusion": None,
            "run_started_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:05:00Z",
        }
    ]
    (ci,) = summarize_runs(runs)
    assert ci.median_duration_seconds is None


def test_markdown_duration_section_rendered():
    runs = [_timed("CI", "2026-01-01T00:00:00Z", "2026-01-01T00:02:00Z")]
    md = render_markdown(summarize_runs(runs))
    assert "## Median run duration" in md
    assert "| CI | 120s |" in md
