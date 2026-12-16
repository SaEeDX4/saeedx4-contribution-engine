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


def _runs():
    runs = [run("ci", c, i + 1) for i, c in enumerate(
        ["success", "failure", "failure"])]
    runs += [run("docs", "success", 1)]
    return runs


def test_cli_streaks_markdown(tmp_path, capsys):
    assert main([_write(tmp_path, _runs()), "--streaks"]) == 0
    out = capsys.readouterr().out
    assert "## Current failure streaks" in out
    assert "- ci: 2 consecutive failure(s)" in out
    section = out.split("## Current failure streaks")[1]
    assert "- docs:" not in section


def test_cli_streaks_json(tmp_path, capsys):
    path = _write(tmp_path, _runs())
    assert main([path, "--format", "json", "--streaks"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["failure_streaks"] == {"ci": 2, "docs": 0}


def test_cli_streaks_none(tmp_path, capsys):
    assert main([_write(tmp_path, [run("ci", "success", 1)]),
                 "--streaks"]) == 0
    section = capsys.readouterr().out.split("## Current failure streaks")[1]
    assert "None." in section


def test_cli_without_streaks_unchanged(tmp_path, capsys):
    assert main([_write(tmp_path, _runs())]) == 0
    assert "failure streaks" not in capsys.readouterr().out
