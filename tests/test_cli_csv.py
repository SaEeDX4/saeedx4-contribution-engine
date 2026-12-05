import json

from gh_health.cli import main


def test_cli_csv_format(tmp_path, capsys):
    payload = {"workflow_runs": [
        {"name": "ci", "status": "completed", "conclusion": "success",
         "created_at": "2026-01-01T00:00:00Z",
         "run_started_at": "2026-01-01T00:00:00Z",
         "updated_at": "2026-01-01T00:01:00Z"},
    ]}
    path = tmp_path / "runs.json"
    path.write_text(json.dumps(payload))
    assert main([str(path), "--format", "csv"]) == 0
    out = capsys.readouterr().out
    assert out.startswith("workflow,total,succeeded,failed")
    assert "ci,1,1,0" in out
