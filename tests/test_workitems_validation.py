import json

import pytest

from executor.workitems import load_workitems


def _stage(root, dirname, item_id, files, priority=10):
    item_dir = root / "executor" / "workitems" / dirname
    entries = []
    for source, dest, content in files:
        path = item_dir / source
        path.parent.mkdir(parents=True, exist_ok=True)
        if content is not None:
            path.write_text(content)
        entries.append({"source": source, "dest": dest})
    item_dir.mkdir(parents=True, exist_ok=True)
    (item_dir / "manifest.json").write_text(json.dumps({
        "id": item_id, "title": "t", "repo": "saeedx4-contribution-engine",
        "priority": priority, "commit_subject": "feat: t",
        "acceptance": "python -m pytest -q", "files": entries,
    }))


def test_valid_items_load_in_priority_order(tmp_path):
    _stage(tmp_path, "WI-2", "WI-2026-002",
           [("files/a.py", "a.py", "x = 1\n")], priority=20)
    _stage(tmp_path, "WI-1", "WI-2026-001",
           [("files/b.py", "pkg/b.py", "y = 2\n")], priority=10)
    items = load_workitems(tmp_path)
    assert [i.id for i in items] == ["WI-2026-001", "WI-2026-002"]


def test_duplicate_id_rejected(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001", [("files/a.py", "a.py", "x\n")])
    _stage(tmp_path, "WI-1b", "WI-2026-001", [("files/b.py", "b.py", "y\n")])
    with pytest.raises(ValueError, match="duplicate"):
        load_workitems(tmp_path)


def test_dest_escaping_repo_rejected(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001",
           [("files/a.py", "../outside.py", "x\n")])
    with pytest.raises(ValueError, match="escapes"):
        load_workitems(tmp_path)


def test_missing_source_rejected(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001",
           [("files/a.py", "a.py", None)])
    with pytest.raises(ValueError, match="missing source"):
        load_workitems(tmp_path)
