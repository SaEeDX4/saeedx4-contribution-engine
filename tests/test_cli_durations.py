import json

from gh_health.cli import main


def run(name, seconds):
    return {"name": name, "status": "completed", "conclusion": "success",
            "created_at": "2026-01-01T00:00:00Z",
            "run_started_at": "2026-01-01T00:00:00Z",
            "updated_at": f"2026-01-01T00:{seconds // 60:02d}:{seconds % 60:02d}Z"}


def _write(tmp_path, runs):
    path = tmp_path / "runs.json"
    path.write_text(json.dumps({"workflow_runs": runs}))
    return str(path)


def _runs():
    return [run("ci", 60), run("ci", 120), run("docs", 30)]


def test_cli_durations_markdown(tmp_path, capsys):
    assert main([_write(tmp_path, _runs()), "--durations"]) == 0
    out = capsys.readouterr().out
    assert "## Duration statistics" in out
    assert "- ci: median 90s" in out
    assert "over 2 run(s)" in out
    # Slowest median first.
    section = out.split("## Duration statistics")[1]
    assert section.index("- ci:") < section.index("- docs:")


def test_cli_durations_json(tmp_path, capsys):
    path = _write(tmp_path, _runs())
    assert main([path, "--format", "json", "--durations"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["duration_stats"]["ci"]["count"] == 2
    assert payload["duration_stats"]["ci"]["median_seconds"] == 90.0
    assert payload["duration_stats"]["docs"]["max_seconds"] == 30.0


def test_cli_durations_no_data(tmp_path, capsys):
    runs = [{"name": "ci", "status": "in_progress", "conclusion": None}]
    assert main([_write(tmp_path, runs), "--durations"]) == 0
    section = capsys.readouterr().out.split("## Duration statistics")[1]
    assert "No duration data." in section


def test_cli_without_durations_unchanged(tmp_path, capsys):
    assert main([_write(tmp_path, _runs())]) == 0
    assert "Duration statistics" not in capsys.readouterr().out
