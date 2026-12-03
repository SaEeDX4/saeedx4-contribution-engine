#!/usr/bin/env python3
"""Coverage gate: fail when total coverage is under a threshold.

Reads a coverage.py JSON report (``coverage json`` output) and checks
``totals.percent_covered`` against a threshold (default 80%). This is
the enforceable half of backlog item B-004: CI can run the gate on the
generated report; publishing the report itself stays a workflow step.

Usage: python tools/coverage_gate.py REPORT.json [--threshold 80]
Exit code: 0 pass, 1 under threshold, 2 usage/input errors.
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path


def percent_covered(report: dict) -> float:
    """Total percent covered from a coverage.py JSON report."""
    totals = report.get("totals")
    if not isinstance(totals, dict) or "percent_covered" not in totals:
        raise ValueError("report has no totals.percent_covered")
    return float(totals["percent_covered"])


def evaluate(report: dict, threshold: float) -> tuple[bool, float]:
    """(passed, percent) for the report against the threshold."""
    percent = percent_covered(report)
    return percent >= threshold, percent


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coverage_gate")
    parser.add_argument("report", help="Path to a coverage.py JSON report.")
    parser.add_argument("--threshold", type=float, default=80.0)
    args = parser.parse_args(argv)
    path = Path(args.report)
    if not path.exists():
        print(f"error: no such file: {path}", file=sys.stderr)
        return 2
    try:
        report = json.loads(path.read_text(encoding="utf-8"))
        passed, percent = evaluate(report, args.threshold)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"error: invalid coverage report: {exc}", file=sys.stderr)
        return 2
    state = "PASS" if passed else "FAIL"
    print(f"coverage {percent:.1f}% vs threshold {args.threshold:.1f}%: {state}")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
