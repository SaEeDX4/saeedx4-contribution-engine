import json

import pytest

from executor.workitems import load_workitems


def _stage(root, dirname, item_id, files, priority=10):
    item_dir = root / "executor" / "workitems" / dirname
    entries = []
    for source, dest, content in files:
        path = item_dir / source
        if content is not None:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(content)
        entries.append({"source": source, "dest": dest})
    item_dir.mkdir(parents=True, exist_ok=True)
    (item_dir / "manifest.json").write_text(json.dumps({
        "id": item_id, "title": "t", "repo": "saeedx4-contribution-engine",
        "priority": priority, "commit_subject": "feat: t",
        "acceptance": "python -m pytest -q", "files": entries,
    }))


def test_source_escaping_item_rejected(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001",
           [("../outside.py", "a.py", None)])
    with pytest.raises(ValueError, match="source escapes"):
        load_workitems(tmp_path)


def test_duplicate_dest_rejected(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001", [
        ("files/a.py", "pkg/mod.py", "x = 1\n"),
        ("files/b.py", "pkg/mod.py", "y = 2\n"),
    ])
    with pytest.raises(ValueError, match="duplicate dest"):
        load_workitems(tmp_path)


def test_non_integer_priority_rejected(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001",
           [("files/a.py", "a.py", "x = 1\n")], priority="high")
    with pytest.raises(ValueError, match="priority is not an integer"):
        load_workitems(tmp_path)


def test_valid_item_still_loads(tmp_path):
    _stage(tmp_path, "WI-1", "WI-2026-001",
           [("files/a.py", "pkg/a.py", "x = 1\n")], priority=10)
    items = load_workitems(tmp_path)
    assert [i.id for i in items] == ["WI-2026-001"]
    assert items[0].priority == 10
