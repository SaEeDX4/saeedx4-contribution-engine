import json
import math

import pytest

from tools.coverage_gate import evaluate, files_below, main


def _report(total=90.0, files=None):
    return {"totals": {"percent_covered": total}, "files": files or {}}


def test_total_percent_out_of_range_rejected():
    for bad in (150.0, -1.0, math.nan, math.inf):
        with pytest.raises(ValueError, match="outside 0-100"):
            evaluate(_report(total=bad), 80.0)


def test_total_percent_boundaries_ok():
    assert evaluate(_report(total=100.0), 80.0) == (True, 100.0)
    assert evaluate(_report(total=0.0), 80.0) == (False, 0.0)


def test_main_corrupt_percent_is_usage_error(tmp_path):
    path = tmp_path / "cov.json"
    path.write_text(json.dumps(_report(total=150.0)))
    assert main([str(path)]) == 2


def test_files_below_skips_corrupt_percents():
    report = _report(files={
        "a.py": {"summary": {"percent_covered": 150.0}},
        "b.py": {"summary": {"percent_covered": math.nan}},
        "c.py": {"summary": {"percent_covered": 50.0}},
    })
    assert files_below(report, 80.0) == [("c.py", 50.0)]


def test_files_below_validates_threshold():
    with pytest.raises(ValueError, match="outside 0-100"):
        files_below(_report(), 150.0)
