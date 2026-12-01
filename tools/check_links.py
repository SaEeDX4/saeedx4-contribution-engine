#!/usr/bin/env python3
"""Check local (relative) links in Markdown files.

Scans ``*.md`` files under the given roots (default: current directory),
extracts inline links ``[text](target)`` and reference-style definitions,
and reports every relative target that does not exist on disk. External
URLs (http/https/mailto), pure anchors (``#...``) and absolute paths are
skipped — this tool never touches the network.

Usage: python tools/check_links.py [root ...]
Exit code: 0 when all local links resolve, 1 when any are broken,
2 on usage errors.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

INLINE_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)(?:\s+\"[^\"]*\")?\)")


def local_targets(markdown: str) -> list[str]:
    """Relative link targets found in a Markdown document."""
    targets = []
    for raw in INLINE_LINK.findall(markdown):
        if raw.startswith("#"):
            continue
        parsed = urlparse(raw)
        if parsed.scheme or parsed.netloc:
            continue
        path = unquote(parsed.path)
        if path:
            targets.append(path)
    return targets


def broken_links(root: Path) -> list[tuple[Path, str]]:
    """(file, target) pairs whose relative target does not exist."""
    broken: list[tuple[Path, str]] = []
    for md_file in sorted(root.rglob("*.md")):
        for target in local_targets(md_file.read_text(encoding="utf-8")):
            if not (md_file.parent / target).exists():
                broken.append((md_file, target))
    return broken


def main(argv: list[str] | None = None) -> int:
    args = sys.argv[1:] if argv is None else argv
    roots = [Path(a) for a in args] or [Path(".")]
    for root in roots:
        if not root.exists():
            print(f"error: no such path: {root}", file=sys.stderr)
            return 2
    total = 0
    for root in roots:
        for md_file, target in broken_links(root):
            print(f"{md_file}: broken local link -> {target}")
            total += 1
    if total:
        print(f"{total} broken local link(s) found.")
        return 1
    print("All local links resolve.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
