"""Tests for the Markdown local-link checker (B-003)."""

from __future__ import annotations

import importlib.util
from pathlib import Path

_SPEC = importlib.util.spec_from_file_location(
    "check_links", Path(__file__).parent.parent / "tools" / "check_links.py"
)
check_links = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(check_links)


def test_detects_deliberately_broken_local_link(tmp_path):
    (tmp_path / "doc.md").write_text("[missing](nope.md) and [ok](real.md)\n")
    (tmp_path / "real.md").write_text("# real\n")
    broken = check_links.broken_links(tmp_path)
    assert broken == [(tmp_path / "doc.md", "nope.md")]


def test_external_and_anchor_links_are_skipped(tmp_path):
    (tmp_path / "doc.md").write_text(
        "[site](https://example.com/x) [mail](mailto:a@b.c) [top](#top)\n"
    )
    assert check_links.broken_links(tmp_path) == []


def test_anchor_suffix_on_local_file_resolves(tmp_path):
    (tmp_path / "doc.md").write_text("[part](real.md#section)\n")
    (tmp_path / "real.md").write_text("# real\n## section\n")
    assert check_links.broken_links(tmp_path) == []


def test_main_exit_codes(tmp_path, capsys):
    (tmp_path / "doc.md").write_text("[missing](gone.md)\n")
    assert check_links.main([str(tmp_path)]) == 1
    (tmp_path / "gone.md").write_text("# here\n")
    assert check_links.main([str(tmp_path)]) == 0
    assert check_links.main([str(tmp_path / "absent")]) == 2


def test_slugify_github_rules():
    from tools.check_links import slugify

    assert slugify("Hello, World!") == "hello-world"
    assert slugify("Step 1: Setup & Config") == "step-1-setup--config"
    assert slugify("snake_case stays") == "snake_case-stays"


def test_heading_slugs(tmp_path):
    from tools.check_links import heading_slugs

    md = "# Title\n\n## Getting Started\n\nText.\n\n### `code` Heading\n"
    assert heading_slugs(md) == {"title", "getting-started", "code-heading"}


def test_broken_anchors_same_file(tmp_path):
    from tools.check_links import broken_anchors

    doc = tmp_path / "a.md"
    doc.write_text("# Real Heading\n\n[ok](#real-heading) [bad](#nope)\n")
    assert broken_anchors(tmp_path) == [(doc, "#nope")]


def test_broken_anchors_cross_file(tmp_path):
    from tools.check_links import broken_anchors

    (tmp_path / "b.md").write_text("## Target Section\n")
    doc = tmp_path / "a.md"
    doc.write_text("[ok](b.md#target-section) [bad](b.md#missing)\n")
    assert broken_anchors(tmp_path) == [(doc, "b.md#missing")]
