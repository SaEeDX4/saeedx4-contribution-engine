import json

from gh_health.cli import main


def run(name, conclusion, day):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z",
            "run_started_at": f"2026-01-{day:02d}T00:00:00Z",
            "updated_at": f"2026-01-{day:02d}T00:01:00Z"}


def declining_payload():
    runs = [run("ci", "success", i + 1) for i in range(5)]
    runs += [run("ci", "failure", i + 6) for i in range(5)]
    return {"workflow_runs": runs}


def test_cli_trend_markdown(tmp_path, capsys):
    path = tmp_path / "runs.json"
    path.write_text(json.dumps(declining_payload()))
    assert main([str(path), "--trend"]) == 0
    out = capsys.readouterr().out
    assert "## Success-rate trend" in out
    assert "- ci: declining" in out


def test_cli_trend_json(tmp_path, capsys):
    path = tmp_path / "runs.json"
    path.write_text(json.dumps(declining_payload()))
    assert main([str(path), "--format", "json", "--trend"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["trend"] == {"ci": {"delta": -1.0, "label": "declining"}}


def test_cli_trend_insufficient_data(tmp_path, capsys):
    payload = {"workflow_runs": [run("ci", "success", 1)]}
    path = tmp_path / "runs.json"
    path.write_text(json.dumps(payload))
    assert main([str(path), "--trend"]) == 0
    out = capsys.readouterr().out
    assert "- ci: insufficient data" in out
