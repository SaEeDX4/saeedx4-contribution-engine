from tools.check_links import broken_anchors, broken_links, heading_slugs


def test_inline_code_example_link_not_flagged(tmp_path):
    (tmp_path / "doc.md").write_text(
        "Write links like `[text](gone.md)` in Markdown.\n")
    assert broken_links(tmp_path) == []


def test_real_link_after_code_span_still_checked(tmp_path):
    (tmp_path / "doc.md").write_text(
        "Example `[x](gone.md)`, real [y](also-gone.md).\n")
    assert broken_links(tmp_path) == [(tmp_path / "doc.md", "also-gone.md")]


def test_double_backtick_span_with_single_backtick(tmp_path):
    (tmp_path / "doc.md").write_text(
        "Use `` `[x](gone.md)` `` to show the syntax.\n")
    assert broken_links(tmp_path) == []


def test_inline_code_anchor_not_flagged(tmp_path):
    (tmp_path / "doc.md").write_text(
        "# Top\n\nAnchor syntax: `[x](#nowhere)`.\n")
    assert broken_anchors(tmp_path) == []


def test_heading_code_span_still_slugs():
    assert heading_slugs("# Using `plan_week`\n") == {"using-plan_week"}
