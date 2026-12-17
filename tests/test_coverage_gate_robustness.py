import json

import pytest

from tools.coverage_gate import evaluate, files_below, main


def _report(files=None, total=90.0):
    return {"totals": {"percent_covered": total}, "files": files or {}}


def test_files_below_skips_malformed_percents():
    report = _report(files={
        "a.py": {"summary": {"percent_covered": "high"}},
        "b.py": {"summary": {"percent_covered": None}},
        "c.py": {"summary": {"percent_covered": True}},
        "d.py": {"summary": {"percent_covered": 50.0}},
    })
    assert files_below(report, 80.0) == [("d.py", 50.0)]


def test_evaluate_rejects_out_of_range_threshold():
    with pytest.raises(ValueError, match="outside 0-100"):
        evaluate(_report(), 150.0)
    with pytest.raises(ValueError, match="outside 0-100"):
        evaluate(_report(), -5.0)


def test_main_out_of_range_threshold_is_usage_error(tmp_path):
    path = tmp_path / "cov.json"
    path.write_text(json.dumps(_report()))
    assert main([str(path), "--threshold", "150"]) == 2
    assert main([str(path), "--per-file-threshold", "-1"]) == 2


def test_main_malformed_per_file_percent_still_verdicts(tmp_path):
    path = tmp_path / "cov.json"
    path.write_text(json.dumps(_report(files={
        "a.py": {"summary": {"percent_covered": "high"}},
    })))
    assert main([str(path), "--per-file-threshold", "80"]) == 0
