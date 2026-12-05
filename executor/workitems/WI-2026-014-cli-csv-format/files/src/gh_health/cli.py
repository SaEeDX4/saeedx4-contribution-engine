"""Command line entry point: read workflow-runs JSON, print a health report."""

from __future__ import annotations

import argparse
import json
import sys

from .flaky import detect_flaky
from .report import render_csv, render_json, render_markdown, summarize_runs


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="gh-health")
    parser.add_argument(
        "input",
        nargs="?",
        default="-",
        help="Path to a workflow-runs JSON file (default: stdin).",
    )
    parser.add_argument(
        "--flaky",
        action="store_true",
        help="Include flaky-workflow detection in the output.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "csv"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    args = parser.parse_args(argv)
    raw = sys.stdin.read() if args.input == "-" else open(args.input, encoding="utf-8").read()
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON input: {exc}", file=sys.stderr)
        return 2
    runs = data.get("workflow_runs", []) if isinstance(data, dict) else []
    health = summarize_runs(runs)
    if args.format == "csv":
        sys.stdout.write(render_csv(health))
        return 0
    if args.format == "json":
        if args.flaky:
            payload = json.loads(render_json(health))
            payload["flaky_workflows"] = detect_flaky(runs)
            sys.stdout.write(json.dumps(payload, indent=2) + "\n")
        else:
            sys.stdout.write(render_json(health))
    else:
        sys.stdout.write(render_markdown(health))
        if args.flaky:
            flaky = detect_flaky(runs)
            sys.stdout.write("\n## Flaky workflows\n\n")
            if flaky:
                for name in flaky:
                    sys.stdout.write(f"- {name}\n")
            else:
                sys.stdout.write("None detected.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
