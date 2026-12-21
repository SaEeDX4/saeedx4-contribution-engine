import json

from gh_health.cli import main


def _write(tmp_path, payload):
    path = tmp_path / "runs.json"
    path.write_text(payload if isinstance(payload, str) else json.dumps(payload))
    return str(path)


def test_missing_input_file_is_named_error(tmp_path, capsys):
    assert main([str(tmp_path / "nope.json")]) == 2
    assert "cannot read input" in capsys.readouterr().err


def test_workflow_runs_not_a_list_rejected(tmp_path, capsys):
    assert main([_write(tmp_path, {"workflow_runs": "nope"})]) == 2
    assert "workflow_runs list" in capsys.readouterr().err


def test_top_level_list_rejected_not_empty_report(tmp_path, capsys):
    assert main([_write(tmp_path, [{"name": "ci"}])]) == 2
    captured = capsys.readouterr()
    assert "workflow_runs list" in captured.err
    assert "no runs" not in captured.out


def test_non_object_run_entry_named(tmp_path, capsys):
    payload = {"workflow_runs": [{"name": "ci"}, 42]}
    assert main([_write(tmp_path, payload)]) == 2
    assert "workflow_runs[1] is not an object" in capsys.readouterr().err


def test_valid_and_empty_inputs_still_work(tmp_path, capsys):
    run = {"name": "ci", "status": "completed", "conclusion": "success"}
    assert main([_write(tmp_path, {"workflow_runs": [run]})]) == 0
    assert "| ci |" in capsys.readouterr().out
    assert main([_write(tmp_path, {})]) == 0
    assert "no runs" in capsys.readouterr().out
