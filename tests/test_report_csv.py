import csv
import io

from gh_health.report import render_csv, summarize_runs


def run(name, conclusion, status="completed"):
    return {"name": name, "status": status, "conclusion": conclusion,
            "created_at": "2026-01-01T00:00:00Z",
            "run_started_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:02:00Z"}


def test_render_csv_rows():
    health = summarize_runs([run("ci", "success"), run("ci", "failure")])
    rows = list(csv.reader(io.StringIO(render_csv(health))))
    assert rows[0][0] == "workflow"
    assert rows[1][0] == "ci"
    assert rows[1][1] == "2"
    assert rows[1][6] == "0.5000"
    assert rows[1][7] == "120.0"


def test_render_csv_empty_has_header_only():
    rows = list(csv.reader(io.StringIO(render_csv([]))))
    assert len(rows) == 1
