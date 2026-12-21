"""Combined push accounting for the two authorized repositories.

Owner directive (2026-11-16, permanent): the Single Push Day cap (1) and
the Three Push Day cap (3) apply to the COMBINED automated activity of
``saeedx4-contribution-engine`` and ``saeedx4-achievement-lab`` — never
per repository. Standard days have no push cap (their 3-10 slots are
opportunities, not pushes).

Definitions (kept strictly separate, per the directive):
- PUSH: one operation that updates a remote branch — a direct branch
  push, a push of automated commits to a branch, or a pull-request
  merge that updates the target branch. A push may carry many commits.
- COMMIT, PULL REQUEST, CONTRIBUTION: tracked as their own metrics;
  one push != one commit != one contribution.

Every push must first *claim* its plan slot. Claims are idempotent:
the same idempotency key (week_id + date + slot index) can be claimed
exactly once, so a workflow retry or duplicate run can never create an
extra push. State is a JSON file written atomically; it survives
restarts and partial failures. An empty backlog resolves a slot as a
recorded no-op — never as a fabricated push.
"""

from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from pathlib import Path

AUTHORIZED_REPOS = ("saeedx4-contribution-engine", "saeedx4-achievement-lab")

# Daily automated-push caps by day kind (combined across both repos).
CAPS = {"single_push": 1, "three_push": 3, "standard": None}


class CapExceeded(RuntimeError):
    """Raised when a push would exceed the day's combined cap."""


@dataclass
class PushLedger:
    path: Path
    state: dict

    @classmethod
    def load(cls, path: Path) -> "PushLedger":
        path = Path(path)
        if path.exists():
            return cls(path, json.loads(path.read_text()))
        return cls(path, {"claims": {}, "events": []})

    def _save(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        tmp = self.path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.state, indent=2))
        tmp.replace(self.path)

    # -- queries ---------------------------------------------------------
    def pushes_on(self, day: date) -> int:
        return sum(
            1
            for c in self.state["claims"].values()
            if c["date"] == day.isoformat() and c["status"] == "pushed"
        )

    def _reserved_on(self, day: date) -> int:
        """Slots counting against the day's cap: claimed or pushed.

        A claim reserves cap room until it resolves — counting only
        pushed slots would let two claims on a Single Push Day both
        record pushes and breach the combined cap. A recorded no-op
        releases its reservation, so an empty-backlog slot never
        blocks a later slot that day.
        """
        return sum(
            1
            for c in self.state["claims"].values()
            if c["date"] == day.isoformat()
            and c["status"] in ("claimed", "pushed")
        )

    def claims_on(self, day: date) -> list[dict]:
        """All push claims recorded for a local date, key included,
        sorted by key — the audit view behind pushes_on()."""
        rows = [
            {**claim, "key": key}
            for key, claim in self.state["claims"].items()
            if claim["date"] == day.isoformat()
        ]
        return sorted(rows, key=lambda r: r["key"])

    def day_summary(self, day: date) -> dict:
        """Status counts for one local date, built on claims_on().

        {"date", "pushed", "noop", "claimed", "repos"} — the compact
        audit line behind the verification sweeps' per-day checks;
        "repos" is the sorted set of repos holding a claim that day.
        """
        rows = self.claims_on(day)
        summary: dict = {
            "date": day.isoformat(),
            "pushed": 0,
            "noop": 0,
            "claimed": 0,
        }
        repos = set()
        for row in rows:
            if row["status"] in ("pushed", "noop", "claimed"):
                summary[row["status"]] += 1
            repos.add(row["repo"])
        summary["repos"] = sorted(repos)
        return summary

    def week_summary(self, monday: date) -> dict:
        """Audit view of one Mon-Sun week, built on day_summary().

        {"week_id", "monday", "days": [7 day summaries Mon..Sun],
        "pushed", "noop", "claimed"} — the weekly compliance check
        reads this instead of stitching seven day_summary calls (and
        their totals) together by hand.
        """
        if monday.weekday() != 0:
            raise ValueError("week must start on a Monday")
        days = [self.day_summary(monday + timedelta(days=i)) for i in range(7)]
        iso = monday.isocalendar()
        return {
            "week_id": f"{iso.year}-W{iso.week:02d}",
            "monday": monday.isoformat(),
            "days": days,
            "pushed": sum(d["pushed"] for d in days),
            "noop": sum(d["noop"] for d in days),
            "claimed": sum(d["claimed"] for d in days),
        }

    def metric(self, kind: str) -> int:
        return sum(1 for e in self.state["events"] if e["metric"] == kind)

    # -- mutations -------------------------------------------------------
    def claim_push(
        self,
        *,
        week_id: str,
        day: date,
        day_kind: str,
        slot_index: int,
        repo: str,
    ) -> str:
        """Reserve one push slot. Returns the idempotency key.

        Re-claiming the same key returns it without side effects (safe
        retry). Raises CapExceeded if the day's combined cap is full,
        ValueError for an unauthorized repository or unknown day kind.
        """
        if repo not in AUTHORIZED_REPOS:
            raise ValueError(f"repository not authorized: {repo}")
        if isinstance(slot_index, bool) or not isinstance(slot_index, int) \
                or slot_index < 0:
            raise ValueError(f"slot_index is not a non-negative integer: {slot_index!r}")
        if day_kind not in CAPS:
            raise ValueError(f"unknown day kind: {day_kind}")
        if not isinstance(week_id, str) or not week_id.strip()                 or ":" in week_id:
            raise ValueError(
                f"week_id must be a non-empty string without ':': {week_id!r}"
            )
        if isinstance(day, datetime) or not isinstance(day, date):
            raise ValueError(f"day must be a date, not {type(day).__name__}")
        key = f"{week_id}:{day.isoformat()}:push:{slot_index}"
        existing = self.state["claims"].get(key)
        if existing is not None:
            return key  # idempotent retry — no new claim, no extra push
        cap = CAPS[day_kind]
        if cap is not None and self._reserved_on(day) >= cap:
            raise CapExceeded(
                f"{day} ({day_kind}) combined push cap {cap} already reached"
            )
        self.state["claims"][key] = {
            "date": day.isoformat(),
            "day_kind": day_kind,
            "repo": repo,
            "status": "claimed",
        }
        self._save()
        return key

    def record_push(self, key: str, *, commits: int, pull_request: bool) -> None:
        """Mark a claimed slot as actually pushed and log the separate
        metrics (push / commits / pull request) distinctly."""
        claim = self.state["claims"].get(key)
        if claim is None:
            raise KeyError(f"unknown claim: {key}")
        if isinstance(commits, bool) or not isinstance(commits, int)                 or commits < 0:
            raise ValueError(
                f"commits is not a non-negative integer: {commits!r}"
            )
        if claim["status"] == "pushed":
            return  # retry of the recording step itself is a no-op
        if claim["status"] == "noop":
            raise ValueError(
                f"claim {key} was resolved as a no-op and cannot be pushed"
            )
        claim["status"] = "pushed"
        self.state["events"].append(
            {"metric": "push", "key": key, "repo": claim["repo"], "date": claim["date"]}
        )
        for _ in range(commits):
            self.state["events"].append(
                {"metric": "commit", "key": key, "repo": claim["repo"], "date": claim["date"]}
            )
        if pull_request:
            self.state["events"].append(
                {"metric": "pull_request", "key": key, "repo": claim["repo"], "date": claim["date"]}
            )
        self._save()

    def record_noop(self, key: str, *, reason: str) -> None:
        """Resolve a claimed slot as an honest no-op (e.g. empty backlog).
        A no-op never counts as a push."""
        claim = self.state["claims"].get(key)
        if claim is None:
            raise KeyError(f"unknown claim: {key}")
        if not isinstance(reason, str) or not reason.strip():
            raise ValueError("no-op reason must be a non-empty string")
        if claim["status"] == "noop":
            return  # retry of the recording step itself is a no-op
        if claim["status"] == "pushed":
            raise ValueError(
                f"claim {key} was already pushed and cannot be a no-op"
            )
        claim["status"] = "noop"
        claim["reason"] = reason
        self._save()

    def record_contribution(self, *, day: date, repo: str, ref: str) -> None:
        """Log a GitHub-attributed contribution once GitHub confirms it.
        Contributions are observed, never assumed from pushes."""
        if repo not in AUTHORIZED_REPOS:
            raise ValueError(f"repository not authorized: {repo}")
        if not isinstance(ref, str) or not ref.strip():
            raise ValueError("contribution ref must be a non-empty string")
        self.state["events"].append(
            {"metric": "contribution", "date": day.isoformat(), "repo": repo, "ref": ref}
        )
        self._save()
