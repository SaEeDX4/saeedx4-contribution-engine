"""Command line entry point: read workflow-runs JSON, print a health report."""

from __future__ import annotations

import argparse
import json
import sys

from .digest import build_digest
from .flaky import detect_flaky, failure_streaks
from .trend import success_trend, trend_label
from .report import (
    duration_stats,
    render_csv,
    render_json,
    render_markdown,
    summarize_runs,
)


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
        "--trend",
        action="store_true",
        help="Include per-workflow success-rate trend in the output.",
    )
    parser.add_argument(
        "--streaks",
        action="store_true",
        help="Include current consecutive-failure streaks in the output.",
    )
    parser.add_argument(
        "--durations",
        action="store_true",
        help="Include per-workflow duration statistics in the output.",
    )
    parser.add_argument(
        "--digest",
        metavar="WEEK_LABEL",
        default=None,
        help="Print the weekly health digest for WEEK_LABEL "
        "(e.g. 2026-W50) instead of the report.",
    )
    parser.add_argument(
        "--format",
        choices=("markdown", "json", "csv"),
        default="markdown",
        help="Output format (default: markdown).",
    )
    args = parser.parse_args(argv)
    if args.input == "-":
        raw = sys.stdin.read()
    else:
        try:
            with open(args.input, encoding="utf-8") as handle:
                raw = handle.read()
        except OSError as exc:
            print(f"error: cannot read input {args.input}: {exc}", file=sys.stderr)
            return 2
    try:
        data = json.loads(raw)
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON input: {exc}", file=sys.stderr)
        return 2
    if not isinstance(data, dict) or not isinstance(
        data.get("workflow_runs", []), list
    ):
        print(
            "error: input must be a JSON object with a workflow_runs list",
            file=sys.stderr,
        )
        return 2
    runs = data.get("workflow_runs", [])
    for index, run in enumerate(runs):
        if not isinstance(run, dict):
            print(
                f"error: workflow_runs[{index}] is not an object",
                file=sys.stderr,
            )
            return 2
    if args.digest is not None:
        sys.stdout.write(build_digest(runs, args.digest))
        return 0
    health = summarize_runs(runs)
    if args.format == "csv":
        sys.stdout.write(render_csv(health))
        return 0
    if args.format == "json":
        if args.flaky or args.trend or args.streaks or args.durations:
            payload = json.loads(render_json(health))
            if args.flaky:
                payload["flaky_workflows"] = detect_flaky(runs)
            if args.trend:
                payload["trend"] = {
                    name: {"delta": delta, "label": trend_label(delta)}
                    for name, delta in sorted(success_trend(runs).items())
                }
            if args.streaks:
                payload["failure_streaks"] = {
                    name: streak
                    for name, streak in sorted(failure_streaks(runs).items())
                }
            if args.durations:
                payload["duration_stats"] = duration_stats(runs)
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
        if args.trend:
            trends = success_trend(runs)
            sys.stdout.write("\n## Success-rate trend\n\n")
            if trends:
                for name in sorted(trends):
                    sys.stdout.write(f"- {name}: {trend_label(trends[name])}\n")
            else:
                sys.stdout.write("No workflow runs recorded.\n")
        if args.streaks:
            streaks = {
                n: s for n, s in failure_streaks(runs).items() if s >= 1
            }
            sys.stdout.write("\n## Current failure streaks\n\n")
            if streaks:
                for name in sorted(streaks, key=lambda n: (-streaks[n], n)):
                    sys.stdout.write(
                        f"- {name}: {streaks[name]} consecutive failure(s)\n"
                    )
            else:
                sys.stdout.write("None.\n")
        if args.durations:
            stats = duration_stats(runs)
            sys.stdout.write("\n## Duration statistics\n\n")
            if stats:
                for name in sorted(
                    stats, key=lambda n: (-stats[n]["median_seconds"], n)
                ):
                    s = stats[name]
                    sys.stdout.write(
                        f"- {name}: median {s['median_seconds']:.0f}s, "
                        f"p95 {s['p95_seconds']:.0f}s, "
                        f"max {s['max_seconds']:.0f}s "
                        f"over {s['count']} run(s)\n"
                    )
            else:
                sys.stdout.write("No duration data.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
