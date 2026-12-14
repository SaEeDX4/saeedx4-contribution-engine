from tools.check_links import broken_anchors, broken_links, heading_slugs


def test_fenced_example_link_not_flagged(tmp_path):
    (tmp_path / "doc.md").write_text(
        "Example:\n\n```markdown\n[missing](gone.md)\n```\n")
    assert broken_links(tmp_path) == []


def test_link_after_fence_still_checked(tmp_path):
    (tmp_path / "doc.md").write_text(
        "```\n[example](gone.md)\n```\n\n[real](also-gone.md)\n")
    assert broken_links(tmp_path) == [(tmp_path / "doc.md", "also-gone.md")]


def test_fenced_heading_creates_no_anchor(tmp_path):
    (tmp_path / "doc.md").write_text(
        "```\n# Example Heading\n```\n\n[link](#example-heading)\n")
    assert heading_slugs("# Real\n\n```\n# Fake\n```\n") == {"real"}
    assert broken_anchors(tmp_path) == [
        (tmp_path / "doc.md", "#example-heading")]


def test_tilde_fence_and_unclosed_fence(tmp_path):
    (tmp_path / "a.md").write_text("~~~\n[x](gone.md)\n~~~\n")
    (tmp_path / "b.md").write_text("```\n[x](gone.md)\n")
    assert broken_links(tmp_path) == []
