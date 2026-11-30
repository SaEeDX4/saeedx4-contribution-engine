"""Production executor entry point.

Safety model (all checks run before any work, in this order):
1. Emergency stop: if ``AUTOMATION_PAUSED`` exists in the repo root,
   exit 0 doing nothing. (Owner-controlled, see OPERATIONS.md.)
2. Activation gate: ``PRODUCTION_ACTIVE`` must exist and its
   ``effective: YYYY-MM-DD`` date must be today or earlier
   (America/Vancouver). The owner authorized production activation on
   2026-11-29, effective Monday 2026-11-30.
3. The current week's plan must be stored in ``ledger/weeks/``.
4. Only slots whose planned time has passed are eligible, earliest
   first, and at most ONE push happens per run. A minimum separation
   of 90 minutes since the last recorded push is enforced, so late or
   clustered scheduler deliveries can never bunch pushes together.
5. The slot is claimed in the combined PushLedger (planner/accounting)
   BEFORE pushing; special-day caps are enforced there and can never
   be exceeded. The ledger + executor state + expected-contribution
   entry are committed in the SAME commit as the work itself, so the
   record can never claim a push that did not happen.
6. The work item's acceptance command must pass before committing;
   on failure the run fails loudly and nothing is pushed.
7. If no unapplied work item exists, the slot resolves to a recorded
   no-op (step summary + local state note). A no-op never creates a
   commit or a push. Work is never fabricated.

Attribution: commits are authored and committed as
``SaEeDX4 <198836972+SaEeDX4@users.noreply.github.com>`` and carry a
disclosure block (Automated-By / Run-ID / standing authorization).
Pushes go to ``main`` of the engine repository using the
``AUTOMATION_PAT`` credential supplied by the workflow environment.
(v1 scope: engine-targeted items; lab-targeted items are skipped as
recorded no-ops until the cross-repo ledger strategy lands.)
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from planner.accounting import CapExceeded, PushLedger  # noqa: E402
from planner.weekly import WeekPlan, week_monday  # noqa: E402
from executor.workitems import ENGINE_REPO, WorkItem, load_workitems  # noqa: E402

TZ = ZoneInfo("America/Vancouver")
MIN_PUSH_SEPARATION = timedelta(minutes=90)
AUTHOR_NAME = "SaEeDX4"
AUTHOR_EMAIL = "198836972+SaEeDX4@users.noreply.github.com"


def _now() -> datetime:
    return datetime.now(TZ)


def _read_effective_date(root: Path) -> date | None:
    marker = Path(root) / "PRODUCTION_ACTIVE"
    if not marker.exists():
        return None
    for line in marker.read_text().splitlines():
        line = line.strip()
        if line.startswith("effective:"):
            return date.fromisoformat(line.split(":", 1)[1].strip())
    return None


def _load_state(root: Path) -> dict:
    path = Path(root) / "ledger" / "executor-state.json"
    if path.exists():
        return json.loads(path.read_text())
    return {"applied": [], "last_push_at": None, "noops": []}


def _save_state(root: Path, state: dict) -> None:
    path = Path(root) / "ledger" / "executor-state.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(state, indent=2))
    tmp.replace(path)


def _git(root: Path, *args: str, check: bool = True) -> subprocess.CompletedProcess:
    return subprocess.run(
        ["git", "-C", str(root), *args],
        capture_output=True, text=True, check=check,
    )


def decide(root: Path, now: datetime) -> tuple[str, object]:
    """Pure decision step (unit-tested): returns (action, payload).

    action is one of: paused, not_active, no_plan, no_due_slot,
    too_soon, execute (payload = (day_plan, slot_index, slot_time)).
    """
    root = Path(root)
    if (root / "AUTOMATION_PAUSED").exists():
        return "paused", None
    effective = _read_effective_date(root)
    if effective is None or now.date() < effective:
        return "not_active", effective
    monday = week_monday(now.date())
    plan_path = root / "ledger" / "weeks" / f"week-{monday.isocalendar()[0]}-W{monday.isocalendar()[1]:02d}.json"
    if not plan_path.exists():
        return "no_plan", plan_path
    plan = WeekPlan.from_dict(json.loads(plan_path.read_text()))
    day_plan = next((d for d in plan.days if d.day == now.date()), None)
    if day_plan is None:
        return "no_plan", plan_path
    slots = day_plan.push_times or day_plan.opportunity_times
    ledger = PushLedger.load(root / "ledger" / "push-ledger.json")
    claimed = {
        int(key.rsplit(":", 1)[1])
        for key, claim in ledger.state["claims"].items()
        if claim["date"] == now.date().isoformat()
    }
    state = _load_state(root)
    last_push = (
        datetime.fromisoformat(state["last_push_at"]) if state.get("last_push_at") else None
    )
    for index, slot_time in enumerate(slots):
        if slot_time > now or index in claimed:
            continue
        if last_push is not None and now - last_push < MIN_PUSH_SEPARATION:
            return "too_soon", last_push
        return "execute", (day_plan, index, slot_time)
    return "no_due_slot", None


def _summary(text: str) -> None:
    print(text)
    summary_path = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary_path:
        with open(summary_path, "a", encoding="utf-8") as fh:
            fh.write(text + "\n")


def execute(root: Path, now: datetime, day_plan, slot_index: int) -> int:
    root = Path(root)
    items = load_workitems(root)
    state = _load_state(root)
    applied = set(state["applied"])
    item: WorkItem | None = next(
        (i for i in items if i.id not in applied and i.repo == ENGINE_REPO), None
    )
    monday = week_monday(now.date())
    week_id = f"{monday.isocalendar()[0]}-W{monday.isocalendar()[1]:02d}"
    ledger = PushLedger.load(root / "ledger" / "push-ledger.json")
    repo = item.repo if item else ENGINE_REPO
    try:
        key = ledger.claim_push(
            week_id=week_id, day=now.date(), day_kind=day_plan.kind,
            slot_index=slot_index, repo=repo,
        )
    except CapExceeded as exc:
        _summary(f"Executor: slot claim refused by cap: {exc}")
        return 0
    if ledger.state["claims"][key]["status"] == "pushed":
        _summary(f"Executor: slot {key} already pushed; nothing to do.")
        return 0
    if item is None:
        ledger.record_noop(key, reason="backlog empty — no unapplied work item")
        state["noops"].append({"key": key, "at": now.isoformat(), "reason": "backlog empty"})
        _save_state(root, state)
        _summary(f"Executor: NO-OP for {key} — no unapplied work item. No push created.")
        return 0

    # Apply the work item's files into the checkout.
    for source, dest in item.files:
        target = root / dest
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(source, target)
    # Acceptance gate: the item's tests must pass before anything is pushed.
    if item.acceptance:
        env = dict(os.environ, PYTHONPATH=str(root / "src"))
        result = subprocess.run(
            item.acceptance, shell=True, cwd=root, env=env,
            capture_output=True, text=True,
        )
        if result.returncode != 0:
            _summary(
                f"Executor: acceptance FAILED for {item.id}; nothing pushed.\n"
                + result.stdout[-2000:] + result.stderr[-2000:]
            )
            return 1
    # Record the push + state BEFORE committing, so the records ride
    # the same commit as the work itself.
    ledger.record_push(key, commits=1, pull_request=False)
    state["applied"].append(item.id)
    state["last_push_at"] = now.isoformat()
    _save_state(root, state)
    run_id = os.environ.get("GITHUB_RUN_ID", "local")
    message = (
        f"{item.commit_subject}\n\n"
        f"Backlog item: {item.id} — {item.title}\n"
        f"Plan slot: {key}\n\n"
        f"Automated-By: Muse (SaEeDX4 automation)\n"
        f"Run-ID: {run_id}\n"
        f"Authorized by the repository owner under the standing\n"
        f"production authorization of 2026-11-29.\n"
    )
    _git(root, "config", "user.name", AUTHOR_NAME)
    _git(root, "config", "user.email", AUTHOR_EMAIL)
    # Expected-contribution entry for the verification sweeps, written
    # BEFORE the commit so it rides the same commit as the work.
    expected_path = root / "ledger" / "expected.jsonl"
    with open(expected_path, "a", encoding="utf-8") as fh:
        fh.write(json.dumps({
            "date": now.date().isoformat(), "repo": repo, "kind": "commit",
            "ref": item.id, "slot": key, "work_item": item.id,
        }) + "\n")
    paths = [dest for _, dest in item.files] + [
        "ledger/push-ledger.json", "ledger/executor-state.json",
        "ledger/expected.jsonl",
    ]
    _git(root, "add", "--", *paths)
    _git(root, "commit", "-m", message)
    sha = _git(root, "rev-parse", "HEAD").stdout.strip()
    push = _git(root, "push", "origin", "HEAD:main", check=False)
    if push.returncode != 0:
        _summary(f"Executor: PUSH FAILED for {item.id} ({key}).\n{push.stderr[-2000:]}")
        return 1
    _summary(f"Executor: pushed {item.id} as {sha} for slot {key}.")
    return 0


def main() -> int:
    root = Path(__file__).resolve().parent.parent
    now = _now()
    action, payload = decide(root, now)
    if action == "execute":
        day_plan, slot_index, _slot_time = payload
        return execute(root, now, day_plan, slot_index)
    messages = {
        "paused": "Executor: AUTOMATION_PAUSED present; doing nothing.",
        "not_active": f"Executor: production not active yet (effective: {payload}).",
        "no_plan": f"Executor: no stored week plan at {payload}; doing nothing.",
        "no_due_slot": "Executor: no due unclaimed slot right now.",
        "too_soon": f"Executor: last push at {payload}; minimum separation not met.",
    }
    _summary(messages.get(action, f"Executor: {action}"))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
