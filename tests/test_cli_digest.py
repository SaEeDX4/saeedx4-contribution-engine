import json

from gh_health.cli import main


def run(name, conclusion, day):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z",
            "run_started_at": f"2026-01-{day:02d}T00:00:00Z",
            "updated_at": f"2026-01-{day:02d}T00:01:00Z"}


def _write(tmp_path, runs):
    path = tmp_path / "runs.json"
    path.write_text(json.dumps({"workflow_runs": runs}))
    return str(path)


def test_cli_digest_prints_digest(tmp_path, capsys):
    path = _write(tmp_path, [run("ci", "success", 1), run("ci", "failure", 2)])
    assert main([path, "--digest", "2026-W50"]) == 0
    out = capsys.readouterr().out
    assert "# Workflow health digest — 2026-W50" in out
    assert "Overall: 2 run(s), 1 succeeded, 1 failed" in out
    assert "## Slowest workflows" in out


def test_cli_digest_empty_runs(tmp_path, capsys):
    path = _write(tmp_path, [])
    assert main([path, "--digest", "2026-W50"]) == 0
    assert "No workflow runs recorded." in capsys.readouterr().out


def test_cli_without_digest_still_reports(tmp_path, capsys):
    path = _write(tmp_path, [run("ci", "success", 1)])
    assert main([path]) == 0
    out = capsys.readouterr().out
    assert "# Workflow health report" in out
    assert "digest" not in out
