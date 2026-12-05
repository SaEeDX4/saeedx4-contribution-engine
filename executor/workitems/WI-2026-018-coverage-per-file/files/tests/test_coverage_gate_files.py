import json

from tools.coverage_gate import files_below, main


def report_with_files():
    return {
        "totals": {"percent_covered": 90.0},
        "files": {
            "src/a.py": {"summary": {"percent_covered": 95.0}},
            "src/b.py": {"summary": {"percent_covered": 40.0}},
            "src/c.py": {"summary": {}},
        },
    }


def test_files_below():
    assert files_below(report_with_files(), 80.0) == [("src/b.py", 40.0)]


def test_files_below_no_files_section():
    assert files_below({"totals": {"percent_covered": 1.0}}, 80.0) == []


def test_main_per_file_failure(tmp_path, capsys):
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report_with_files()))
    assert main([str(path), "--per-file-threshold", "80"]) == 1
    out = capsys.readouterr().out
    assert "src/b.py" in out


def test_main_per_file_pass(tmp_path):
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report_with_files()))
    assert main([str(path), "--per-file-threshold", "30"]) == 0
