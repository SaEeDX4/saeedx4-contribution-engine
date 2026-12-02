# Backlog — the only source of automated work

An item is *ready* only when it has an acceptance test. The executor takes
the highest ready item; if none is ready, the slot is a recorded no-op.

## Ready

- [x] B-001: `gh-health` — add median run duration to the health report.
      Acceptance: unit tests cover empty, single and multi-run inputs.
- [x] B-002: `gh-health` — add a `--format json` output mode.
      Acceptance: JSON output validates against a documented schema; tests pass.
- [x] B-003: Link checker for Markdown docs (local links only).
      Acceptance: detects a deliberately broken local link in a fixture; no network calls.
- [~] B-004: Coverage report in CI; fail under 80% for `gh_health`.
      Acceptance: CI job publishes the coverage summary as a step summary.
      Status: the gate tool shipped as WI-2026-007 (tools/coverage_gate.py);
      wiring it into CI remains an owner-side workflow change.

## Ideas (not ready until specified)

- Flaky-workflow detector — specified and staged as WI-2026-005 (+ CLI flag WI-2026-009).
- Weekly health digest generator — specified and staged as WI-2026-006.
- Success-rate trend per workflow — staged as WI-2026-010.
- Anchor-fragment checking for the Markdown link checker — staged as WI-2026-011.
