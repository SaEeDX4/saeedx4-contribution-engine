"""Tests for the gh-health --format json output mode (B-002)."""

from __future__ import annotations

import io
import json
from contextlib import redirect_stdout

from gh_health.cli import main
from gh_health.report import health_to_dict, render_json, summarize_runs

RUNS = {
    "workflow_runs": [
        {"name": "CI", "status": "completed", "conclusion": "success"},
        {"name": "CI", "status": "completed", "conclusion": "failure"},
        {"name": "CI", "status": "in_progress", "conclusion": None},
        {"name": "Verify", "status": "completed", "conclusion": "success"},
    ]
}


def _run_cli(tmp_path, extra_args):
    path = tmp_path / "runs.json"
    path.write_text(json.dumps(RUNS))
    out = io.StringIO()
    with redirect_stdout(out):
        code = main([str(path), *extra_args])
    assert code == 0
    return out.getvalue()


def test_json_output_validates_against_documented_schema(tmp_path):
    data = json.loads(_run_cli(tmp_path, ["--format", "json"]))
    assert data["schema_version"] == 1
    assert [w["name"] for w in data["workflows"]] == ["CI", "Verify"]
    ci = data["workflows"][0]
    assert ci == {
        "name": "CI",
        "total": 3,
        "succeeded": 1,
        "failed": 1,
        "cancelled": 0,
        "in_progress": 1,
        "median_duration_seconds": None,
        "success_rate": 0.5,
    }


def test_default_format_stays_markdown(tmp_path):
    text = _run_cli(tmp_path, [])
    assert text.startswith("# Workflow health report")


def test_render_json_of_empty_report():
    data = json.loads(render_json(summarize_runs([])))
    assert data == {"schema_version": 1, "workflows": []}


def test_health_to_dict_success_rate_bounds():
    health = summarize_runs(RUNS["workflow_runs"])
    for entry in health_to_dict(health)["workflows"]:
        assert 0.0 <= entry["success_rate"] <= 1.0
