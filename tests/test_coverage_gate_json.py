import json

from tools.coverage_gate import main


def report_with_files():
    return {
        "totals": {"percent_covered": 90.0},
        "files": {
            "src/a.py": {"summary": {"percent_covered": 95.0}},
            "src/b.py": {"summary": {"percent_covered": 40.0}},
        },
    }


def _write(tmp_path, report):
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report))
    return str(path)


def test_main_json_pass(tmp_path, capsys):
    path = _write(tmp_path, report_with_files())
    assert main([path, "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is True
    assert payload["percent_covered"] == 90.0
    assert payload["threshold"] == 80.0
    assert payload["files_below"] == []


def test_main_json_total_failure(tmp_path, capsys):
    path = _write(tmp_path, {"totals": {"percent_covered": 50.0}})
    assert main([path, "--format", "json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is False


def test_main_json_per_file(tmp_path, capsys):
    path = _write(tmp_path, report_with_files())
    assert main([path, "--format", "json", "--per-file-threshold", "80"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["passed"] is False
    assert payload["files_below"] == [
        {"path": "src/b.py", "percent_covered": 40.0}
    ]
