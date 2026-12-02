import json

import pytest

from tools.coverage_gate import evaluate, main, percent_covered


def report(percent):
    return {"totals": {"percent_covered": percent, "num_statements": 100}}


def test_percent_covered():
    assert percent_covered(report(87.5)) == 87.5


def test_percent_covered_missing_totals():
    with pytest.raises(ValueError):
        percent_covered({})


def test_evaluate_threshold_boundary():
    assert evaluate(report(80.0), 80.0) == (True, 80.0)
    assert evaluate(report(79.9), 80.0) == (False, 79.9)


def test_main_pass_and_fail(tmp_path, capsys):
    path = tmp_path / "coverage.json"
    path.write_text(json.dumps(report(91.0)))
    assert main([str(path)]) == 0
    assert "PASS" in capsys.readouterr().out
    path.write_text(json.dumps(report(50.0)))
    assert main([str(path), "--threshold", "80"]) == 1
    assert "FAIL" in capsys.readouterr().out


def test_main_missing_file(tmp_path):
    assert main([str(tmp_path / "nope.json")]) == 2
