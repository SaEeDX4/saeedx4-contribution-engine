"""Work-item registry.

A work item is a pre-authored, legitimate unit of work (real code and
tests, written and reviewed by Muse under the owner's standing
authorization) staged under ``executor/workitems/<id>/``:

- ``manifest.json``: id, title, target repo, priority, commit subject,
  the file mapping (source path inside the item's ``files/`` directory
  -> destination path in the target repo) and an acceptance command.
- ``files/...``: the full new contents of every destination file.

The executor applies at most one item per run. An item is applied at
most once ever: applied ids are recorded in ``ledger/executor-state.json``
and committed with the push itself, so the record and the work can never
drift apart. If no unapplied item exists, the slot is an honest no-op —
work is never fabricated to fill a slot.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

ENGINE_REPO = "saeedx4-contribution-engine"

# Destinations a work item may never overwrite: the executor's own
# bookkeeping (committed with the push itself, so overwriting it would
# corrupt the record of what was applied), the owner markers, stored
# week plans, workflow definitions, and other staged work items.
_PROTECTED_DESTS = {
    "ledger/executor-state.json",
    "ledger/push-ledger.json",
    "ledger/expected.jsonl",
    "PRODUCTION_ACTIVE",
    "AUTOMATION_PAUSED",
}
_PROTECTED_PREFIXES = (
    "ledger/weeks/",
    ".github/workflows/",
    "executor/workitems/",
)


@dataclass(frozen=True)
class WorkItem:
    id: str
    title: str
    repo: str
    priority: int
    commit_subject: str
    files: tuple[tuple[Path, str], ...]  # (absolute source, dest rel path)
    acceptance: str | None


def load_workitems(root: Path) -> list[WorkItem]:
    """Load all staged work items under ``root/executor/workitems``,
    ordered by (priority, id) — the executor takes the first unapplied."""
    base = Path(root) / "executor" / "workitems"
    items: list[WorkItem] = []
    if not base.exists():
        return items
    seen_ids: set[str] = set()
    for manifest_path in sorted(base.glob("*/manifest.json")):
        try:
            data = json.loads(manifest_path.read_text())
        except json.JSONDecodeError as exc:
            raise ValueError(f"{manifest_path}: invalid JSON: {exc}") from None
        if not isinstance(data, dict):
            raise ValueError(f"{manifest_path}: manifest is not a JSON object")
        for field in ("id", "title", "repo", "commit_subject"):
            if not isinstance(data.get(field), str) or not data[field].strip():
                raise ValueError(
                    f"{manifest_path}: manifest field {field!r} "
                    "must be a non-empty string"
                )
        acceptance = data.get("acceptance")
        if acceptance is not None and not isinstance(acceptance, str):
            raise ValueError(
                f"{manifest_path}: acceptance must be a string or null"
            )
        item_dir = manifest_path.parent
        item_id = data["id"]
        if item_id in seen_ids:
            raise ValueError(f"duplicate work item id: {item_id}")
        seen_ids.add(item_id)
        if not isinstance(data.get("files"), list) or not data["files"]:
            raise ValueError(f"{item_id}: manifest lists no files")
        priority = data.get("priority", 100)
        if isinstance(priority, bool) or not isinstance(priority, int):
            raise ValueError(
                f"{item_id}: priority is not an integer: {priority!r}"
            )
        dests: set[str] = set()
        for entry in data["files"]:
            if not isinstance(entry, dict) or not all(
                isinstance(entry.get(k), str) and entry[k].strip()
                for k in ("source", "dest")
            ):
                raise ValueError(
                    f"{item_id}: file entries need non-empty string "
                    f"source and dest: {entry!r}"
                )
            source = Path(entry["source"])
            if source.is_absolute() or ".." in source.parts:
                raise ValueError(
                    f"{item_id}: source escapes the work item: "
                    f"{entry['source']}"
                )
            if entry["dest"] in dests:
                raise ValueError(
                    f"{item_id}: duplicate dest: {entry['dest']}"
                )
            dests.add(entry["dest"])
            dest = Path(entry["dest"])
            if dest.is_absolute() or ".." in dest.parts:
                raise ValueError(
                    f"{item_id}: dest escapes the repository: {entry['dest']}"
                )
            if entry["dest"].endswith("/") or dest.name in ("", "."):
                raise ValueError(
                    f"{item_id}: dest does not name a file: {entry['dest']}"
                )
            if entry["dest"] in _PROTECTED_DESTS or entry["dest"].startswith(
                _PROTECTED_PREFIXES
            ):
                raise ValueError(
                    f"{item_id}: dest is protected executor state: "
                    f"{entry['dest']}"
                )
            if not (item_dir / entry["source"]).is_file():
                raise ValueError(
                    f"{item_id}: missing source file: {entry['source']}"
                )
        files = tuple(
            (item_dir / entry["source"], entry["dest"]) for entry in data["files"]
        )
        items.append(
            WorkItem(
                id=data["id"],
                title=data["title"],
                repo=data["repo"],
                priority=int(data.get("priority", 100)),
                commit_subject=data["commit_subject"],
                files=files,
                acceptance=data.get("acceptance"),
            )
        )
    return sorted(items, key=lambda i: (i.priority, i.id))
