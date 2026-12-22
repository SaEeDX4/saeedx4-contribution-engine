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

import html
import re
import sys
from pathlib import Path
from urllib.parse import unquote, urlparse

INLINE_LINK = re.compile(
    r"\[[^\]]*\]\(\s*(<[^<>\n]+>|[^)\s]+)"
    r"(?:\s+(?:\"[^\"]*\"|'[^']*'|\([^)]*\)))?\s*\)"
)


def _unwrap_target(raw: str) -> str:
    """Destination without its angle brackets, if it has them:
    [x](<my file.md>) links the path "my file.md"."""
    if len(raw) >= 2 and raw.startswith("<") and raw.endswith(">"):
        return raw[1:-1]
    return raw

_FENCE = re.compile(r"^(```|~~~)", re.MULTILINE)


def _strip_fenced_code(markdown: str) -> str:
    """Markdown with fenced code blocks removed.

    Links and headings inside ``` / ~~~ fences are examples being
    shown, not links to follow or anchors that exist; scanning them
    produces false broken-link reports on docs that document Markdown
    syntax itself. An unclosed fence swallows the rest of the file,
    which is also how renderers treat it.
    """
    kept: list[str] = []
    in_fence = False
    for line in markdown.splitlines():
        if _FENCE.match(line):
            in_fence = not in_fence
            continue
        if not in_fence:
            kept.append(line)
    return "\n".join(kept)


_INLINE_CODE = re.compile(r"(`+)(?:(?!\1|\n\n).)+?\1", re.DOTALL)


def _strip_inline_code(markdown: str) -> str:
    """Markdown with inline code spans removed.

    A link shown inside backticks is syntax being documented, not a
    link to follow — the inline counterpart of _strip_fenced_code.
    Spans may cross a single newline but not a blank line, matching
    how renderers treat them; heading text is NOT stripped this way
    (a code span in a heading still contributes to its anchor slug).
    """
    return _INLINE_CODE.sub("", markdown)


def local_targets(markdown: str) -> list[str]:
    """Relative link targets found in a Markdown document."""
    targets = []
    for raw in INLINE_LINK.findall(_strip_inline_code(_strip_fenced_code(markdown))):
        raw = _unwrap_target(raw)
        if raw.startswith("#"):
            continue
        parsed = urlparse(raw)
        if parsed.scheme or parsed.netloc:
            continue
        path = unquote(parsed.path)
        if path:
            targets.append(path)
    return targets


def slugify(heading: str) -> str:
    """GitHub's anchor slug for a heading: lowercase, drop punctuation
    (keeping letters, digits, spaces, hyphens and underscores), then
    spaces become hyphens."""
    text = heading.strip().lower()
    text = "".join(ch for ch in text if ch.isalnum() or ch in " -_")
    return text.replace(" ", "-")


_HEADING = re.compile(r"^#{1,6}\s+(.*?)\s*#*\s*$", re.MULTILINE)


_SETEXT_UNDERLINE = re.compile(r"^\s*(=+|-+)\s*$")
_LIST_ITEM = re.compile(r"^(?:[-*+]|\d+[.)])\s")


def _heading_texts(markdown: str) -> list[str]:
    """Heading texts in document order: ATX (## ...) and setext
    (text underlined with === or ---), fenced code excluded.

    YAML front matter is skipped — its closing --- would otherwise
    turn the last metadata line into a phantom heading. Table header
    rows and list items followed by --- are not headings either.
    """
    lines = _strip_fenced_code(markdown).splitlines()
    start = 0
    if lines and lines[0].strip() == "---":
        for j in range(1, len(lines)):
            if lines[j].strip() in ("---", "..."):
                start = j + 1
                break
    texts: list[str] = []
    i = start
    while i < len(lines):
        match = _HEADING.match(lines[i])
        if match:
            texts.append(match.group(1))
            i += 1
            continue
        text = lines[i].strip()
        if (
            text
            and not _SETEXT_UNDERLINE.match(text)
            and not text.startswith(("|", ">", "#"))
            and not _LIST_ITEM.match(text)
            and i + 1 < len(lines)
            and _SETEXT_UNDERLINE.match(lines[i + 1])
        ):
            texts.append(text)
            i += 2
            continue
        i += 1
    return texts


def _heading_rendered_text(text: str) -> str:
    """The text a heading renders as, for anchor purposes: link
    destinations and inline HTML tags contribute nothing, images
    contribute no text node, and HTML entities render decoded."""
    text = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", text)  # image: no text
    text = re.sub(r"\[([^\]]+)\]\([^)]*\)", r"\1", text)  # inline link
    text = re.sub(r"\[([^\]]+)\]\[[^\]]*\]", r"\1", text)  # reference link
    text = re.sub(r"<[^>]+>", "", text)  # inline HTML tags
    return html.unescape(text).replace("`", "")


def heading_slugs(markdown: str) -> set[str]:
    """Anchor slugs of all headings in a Markdown document.

    Repeated headings are disambiguated the way GitHub renders them:
    the first "## Setup" is #setup, the second #setup-1, the third
    #setup-2 — so links to a repeated heading resolve instead of
    being reported as broken anchors.
    """
    slugs: set[str] = set()
    seen: dict[str, int] = {}
    for text in _heading_texts(markdown):
        base = slugify(_heading_rendered_text(text))
        count = seen.get(base, 0)
        seen[base] = count + 1
        slugs.add(base if count == 0 else f"{base}-{count}")
    return slugs


def broken_anchors(root: Path) -> list[tuple[Path, str]]:
    """(file, target) pairs whose #fragment matches no heading slug in
    the target Markdown file (same file when the path part is empty)."""
    broken: list[tuple[Path, str]] = []
    slug_cache: dict[Path, set[str]] = {}

    def slugs_of(path: Path) -> set[str]:
        if path not in slug_cache:
            slug_cache[path] = heading_slugs(path.read_text(encoding="utf-8"))
        return slug_cache[path]

    for md_file in sorted(root.rglob("*.md")):
        text = _strip_inline_code(_strip_fenced_code(md_file.read_text(encoding="utf-8")))
        raws = INLINE_LINK.findall(text) + _reference_raws(text)
        for raw in raws:
            parsed = urlparse(_unwrap_target(raw))
            if parsed.scheme or parsed.netloc or not parsed.fragment:
                continue
            target_path = unquote(parsed.path)
            target_file = md_file if not target_path else md_file.parent / target_path
            if target_file.suffix != ".md" or not target_file.exists():
                continue  # missing files are broken_links' job
            if unquote(parsed.fragment) not in slugs_of(target_file):
                broken.append((md_file, raw))
    return broken


_REFERENCE_DEF = re.compile(r"^\[([^\]]+)\]:\s*(<[^<>\n]+>|\S+)", re.MULTILINE)


def _reference_raws(markdown: str) -> list[str]:
    """Raw targets of reference definitions, fragments included.

    broken_anchors needs the fragment that reference_targets strips;
    footnote definitions are skipped here for the same reason.
    """
    return [
        _unwrap_target(raw)
        for label, raw in _REFERENCE_DEF.findall(_strip_inline_code(_strip_fenced_code(markdown)))
        if not label.startswith("^")
    ]


def reference_targets(markdown: str) -> list[str]:
    """Relative targets of reference-style link definitions.

    Definitions look like ``[label]: target`` on their own line. The
    module docstring has always promised to check them; until now only
    inline links were extracted. Footnote definitions (``[^x]: ...``)
    are not links and are skipped, as are external URLs and pure
    anchors — the same rules local_targets applies to inline links.
    """
    targets = []
    for label, raw in _REFERENCE_DEF.findall(_strip_inline_code(_strip_fenced_code(markdown))):
        if label.startswith("^"):
            continue  # footnote definition, not a link
        raw = _unwrap_target(raw)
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
        text = md_file.read_text(encoding="utf-8")
        for target in local_targets(text) + reference_targets(text):
            if not (md_file.parent / target).exists():
                broken.append((md_file, target))
    return broken


def main(argv: list[str] | None = None) -> int:
    args = list(sys.argv[1:] if argv is None else argv)
    output_format = "text"
    if "--format" in args:
        idx = args.index("--format")
        try:
            output_format = args[idx + 1]
        except IndexError:
            print("error: --format needs a value (text|json)", file=sys.stderr)
            return 2
        if output_format not in ("text", "json"):
            print(f"error: unknown format: {output_format}", file=sys.stderr)
            return 2
        del args[idx : idx + 2]
    roots = [Path(a) for a in args] or [Path(".")]
    for root in roots:
        if not root.exists():
            print(f"error: no such path: {root}", file=sys.stderr)
            return 2
    all_broken: list[tuple[Path, str]] = []
    all_anchors: list[tuple[Path, str]] = []
    for root in roots:
        all_broken.extend(broken_links(root))
        all_anchors.extend(broken_anchors(root))
    total = len(all_broken) + len(all_anchors)
    if output_format == "json":
        import json

        print(json.dumps({
            "broken_links": [
                {"file": str(f), "target": t} for f, t in all_broken
            ],
            "broken_anchors": [
                {"file": str(f), "target": t} for f, t in all_anchors
            ],
            "ok": total == 0,
        }, indent=2))
        return 0 if total == 0 else 1
    for md_file, target in all_broken:
        print(f"{md_file}: broken local link -> {target}")
    for md_file, target in all_anchors:
        print(f"{md_file}: broken anchor -> {target}")
    if total:
        print(f"{total} broken local link(s) found.")
        return 1
    print("All local links resolve.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
