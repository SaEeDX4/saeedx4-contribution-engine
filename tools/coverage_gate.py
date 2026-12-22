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
import math
import sys
from pathlib import Path


def percent_covered(report: dict) -> float:
    """Total percent covered from a coverage.py JSON report."""
    totals = report.get("totals")
    if not isinstance(totals, dict) or "percent_covered" not in totals:
        raise ValueError("report has no totals.percent_covered")
    value = totals["percent_covered"]
    if isinstance(value, bool):
        raise ValueError("totals.percent_covered is not a number")
    try:
        percent = float(value)
    except (TypeError, ValueError):
        raise ValueError("totals.percent_covered is not a number") from None
    if not math.isfinite(percent) or not 0.0 <= percent <= 100.0:
        # 150% covered is a corrupt report, not a pass; NaN would
        # otherwise verdict FAIL and print "nan%" as if measured.
        raise ValueError(
            f"totals.percent_covered {percent} is outside 0-100"
        )
    return percent


def evaluate(report: dict, threshold: float) -> tuple[bool, float]:
    """(passed, percent) for the report against the threshold."""
    if not 0.0 <= threshold <= 100.0:
        raise ValueError(f"threshold {threshold} is outside 0-100")
    percent = percent_covered(report)
    return percent >= threshold, percent


def files_below(report: dict, threshold: float) -> list[tuple[str, float]]:
    """(path, percent) for every file under the per-file threshold.

    Reads the coverage.py JSON "files" section; files without a
    usable summary are skipped rather than treated as failures.
    """
    if not math.isfinite(threshold) or not 0.0 <= threshold <= 100.0:
        raise ValueError(f"threshold {threshold} is outside 0-100")
    below: list[tuple[str, float]] = []
    files = report.get("files")
    if not isinstance(files, dict):
        return below
    for path, data in sorted(files.items()):
        summary = data.get("summary") if isinstance(data, dict) else None
        if not isinstance(summary, dict) or "percent_covered" not in summary:
            continue
        if isinstance(summary["percent_covered"], bool):
            continue
        try:
            percent = float(summary["percent_covered"])
        except (TypeError, ValueError):
            continue  # unusable summary: skipped, never a crash
        if not math.isfinite(percent) or not 0.0 <= percent <= 100.0:
            continue  # corrupt measurement: skipped like an unusable one
        if percent < threshold:
            below.append((path, percent))
    return below


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="coverage_gate")
    parser.add_argument("report", help="Path to a coverage.py JSON report.")
    parser.add_argument("--threshold", type=float, default=80.0)
    parser.add_argument(
        "--per-file-threshold",
        type=float,
        default=None,
        help="Also fail when any single file is under this percent.",
    )
    parser.add_argument(
        "--format",
        choices=("text", "json"),
        default="text",
        help="Output format (default: text).",
    )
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
    if args.per_file_threshold is not None and not (
        0.0 <= args.per_file_threshold <= 100.0
    ):
        print(
            f"error: per-file threshold {args.per_file_threshold} "
            "is outside 0-100",
            file=sys.stderr,
        )
        return 2
    below: list[tuple[str, float]] = []
    if args.per_file_threshold is not None:
        below = files_below(report, args.per_file_threshold)
        if below:
            passed = False
    if args.format == "json":
        print(json.dumps({
            "percent_covered": percent,
            "threshold": args.threshold,
            "per_file_threshold": args.per_file_threshold,
            "files_below": [
                {"path": path, "percent_covered": pct} for path, pct in below
            ],
            "passed": passed,
        }, indent=2))
        return 0 if passed else 1
    state = "PASS" if passed else "FAIL"
    print(f"coverage {percent:.1f}% vs threshold {args.threshold:.1f}%: {state}")
    for path, pct in below:
        print(f"file {path}: {pct:.1f}% under per-file threshold "
              f"{args.per_file_threshold:.1f}%")
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
