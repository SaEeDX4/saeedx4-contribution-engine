import json

import pytest

from executor.workitems import load_workitems

BASE = {
    "id": "WI-2026-001", "title": "t", "repo": "saeedx4-contribution-engine",
    "priority": 10, "commit_subject": "feat: t",
    "acceptance": "python -m pytest -q",
    "files": [{"source": "files/a.py", "dest": "a.py"}],
}


def _stage(root, manifest):
    item_dir = root / "executor" / "workitems" / "WI-1"
    (item_dir / "files").mkdir(parents=True)
    (item_dir / "files" / "a.py").write_text("x = 1\n")
    text = manifest if isinstance(manifest, str) else json.dumps(manifest)
    (item_dir / "manifest.json").write_text(text)


def test_missing_title_named(tmp_path):
    _stage(tmp_path, {k: v for k, v in BASE.items() if k != "title"})
    with pytest.raises(ValueError, match="'title'"):
        load_workitems(tmp_path)


def test_files_not_a_list_rejected(tmp_path):
    _stage(tmp_path, {**BASE, "files": {"source": "files/a.py"}})
    with pytest.raises(ValueError, match="lists no files"):
        load_workitems(tmp_path)


def test_entry_without_dest_rejected(tmp_path):
    _stage(tmp_path, {**BASE, "files": [{"source": "files/a.py"}]})
    with pytest.raises(ValueError, match="source and dest"):
        load_workitems(tmp_path)


def test_non_string_acceptance_rejected(tmp_path):
    _stage(tmp_path, {**BASE, "acceptance": 42})
    with pytest.raises(ValueError, match="acceptance must be a string"):
        load_workitems(tmp_path)


def test_invalid_json_named(tmp_path):
    _stage(tmp_path, "{not json")
    with pytest.raises(ValueError, match="invalid JSON"):
        load_workitems(tmp_path)


def test_valid_manifest_still_loads(tmp_path):
    _stage(tmp_path, BASE)
    assert [i.id for i in load_workitems(tmp_path)] == ["WI-2026-001"]
