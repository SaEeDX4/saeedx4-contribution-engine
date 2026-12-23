import json

import pytest

from executor.workitems import load_workitems


def _stage(root, dest):
    item_dir = root / "executor" / "workitems" / "WI-1"
    (item_dir / "files").mkdir(parents=True)
    (item_dir / "files" / "a.py").write_text("x = 1\n")
    (item_dir / "manifest.json").write_text(json.dumps({
        "id": "WI-2026-001", "title": "t",
        "repo": "saeedx4-contribution-engine", "priority": 10,
        "commit_subject": "feat: t", "acceptance": "python -m pytest -q",
        "files": [{"source": "files/a.py", "dest": dest}],
    }))


@pytest.mark.parametrize("dest", [
    "ledger/executor-state.json",
    "ledger/push-ledger.json",
    "ledger/expected.jsonl",
    "ledger/weeks/week-2026-W52.json",
    "PRODUCTION_ACTIVE",
    "AUTOMATION_PAUSED",
    ".github/workflows/ci.yml",
    "executor/workitems/WI-2026-002-x/manifest.json",
])
def test_protected_dest_rejected(tmp_path, dest):
    _stage(tmp_path, dest)
    with pytest.raises(ValueError, match="protected"):
        load_workitems(tmp_path)


@pytest.mark.parametrize("dest", [".", "src/gh_health/"])
def test_dest_naming_no_file_rejected(tmp_path, dest):
    _stage(tmp_path, dest)
    with pytest.raises(ValueError, match="does not name a file"):
        load_workitems(tmp_path)


def test_ordinary_dest_still_loads(tmp_path):
    _stage(tmp_path, "src/gh_health/report.py")
    assert [i.id for i in load_workitems(tmp_path)] == ["WI-2026-001"]
