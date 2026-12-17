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
- Per-workflow flakiness scores (flaky_scores) — staged as WI-2026-022.
- CLI --trend flag (markdown section + JSON trend payload) — staged as WI-2026-023.
- Digest slowest-workflows section (median duration, top 3) — staged as WI-2026-024.
- Per-workflow duration statistics (duration_stats) — staged as WI-2026-025.
- Coverage gate --format json verdict — staged as WI-2026-026.
- Reference-style link definition checking (the checker's documented
  but unimplemented half) — staged as WI-2026-027.
- Ledger day_summary audit view — staged as WI-2026-028.
- plan_for_day lookup for week plans — staged as WI-2026-029.
- CLI --digest flag exposing the weekly digest generator — staged as WI-2026-030.
- Anchor checking for reference-style link definitions — staged as WI-2026-031.
- Link checker ignoring fenced code blocks (examples are not links) — staged as WI-2026-032.
- validate_plan opportunity-separation and slot-date checks — staged as WI-2026-033.
- Ledger week_summary audit view — staged as WI-2026-034.
- Duplicate-check tolerance for malformed run entries — staged as WI-2026-035.
- Work-item manifest validation at load (duplicate ids, escaping dests,
  missing sources) — staged as WI-2026-036.
- Current failure streaks per workflow, surfaced in the digest — staged as WI-2026-037.
- CLI --streaks flag exposing failure streaks (markdown + JSON) — specified as WI-2026-038.
- Mixed naive/aware timestamp normalization in gh-health (sort/duration
  crash on unparseable or naive API timestamps) — specified as WI-2026-039.
- Ledger claims reserving combined-cap room until resolved (two claims
  on a Single Push Day could both record pushes) — specified as WI-2026-040.
- Link checker ignoring inline code spans (syntax examples are not
  links) — specified as WI-2026-041.
- GitHub duplicate-heading anchor disambiguation (#setup-1, #setup-2)
  in the link checker — specified as WI-2026-042.
- Coverage gate tolerance for malformed per-file percents and 0-100
  threshold validation — specified as WI-2026-043.
- validate_plan unknown day kinds, Monday anchor, and timezone-naive
  slot checks — specified as WI-2026-044.
- Work-item manifest source-escape, duplicate-dest, and priority-type
  validation at load — specified as WI-2026-045.
- duration_stats min/p95 (tail latency between median and worst run)
  — specified as WI-2026-046.
- CLI --durations flag exposing duration statistics (markdown + JSON)
  — specified as WI-2026-047.
- Link checker setext heading anchors (===/--- underlines, front
  matter excluded) — specified as WI-2026-048.
- Link checker percent-decoding anchor fragments before matching
  — specified as WI-2026-049.
- Ledger terminal-state symmetry (no-op after push refused) and
  slot-index/contribution input validation — specified as WI-2026-050.
- Work-item manifest shape validation at load (required fields, file
  entry shape, acceptance type, invalid JSON named) — specified as
  WI-2026-051.
- validate_plan reporting naive three-push times instead of raising
  on the separation subtraction — specified as WI-2026-052.
- verify classify() normalizing naive happened_at timestamps
  — specified as WI-2026-053.
