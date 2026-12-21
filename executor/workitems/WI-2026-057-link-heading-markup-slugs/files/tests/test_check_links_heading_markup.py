from tools.check_links import broken_anchors, heading_slugs


def test_link_in_heading_anchors_on_link_text():
    assert heading_slugs("## [Setup Guide](setup.md)\n") == {"setup-guide"}


def test_reference_link_in_heading():
    md = "## [Setup Guide][setup]\n\n[setup]: setup.md\n"
    assert heading_slugs(md) == {"setup-guide"}


def test_entity_in_heading_decoded():
    assert heading_slugs("## Fish &amp; Chips\n") == {"fish--chips"}


def test_html_tag_in_heading_vanishes():
    assert heading_slugs("## H<sub>2</sub>O Levels\n") == {"h2o-levels"}


def test_code_span_heading_unchanged():
    assert heading_slugs("## The `run` Command\n") == {"the-run-command"}


def test_link_to_markup_heading_resolves(tmp_path):
    (tmp_path / "guide.md").write_text("## [Setup Guide](setup.md)\n")
    (tmp_path / "doc.md").write_text("[x](guide.md#setup-guide)\n")
    assert broken_anchors(tmp_path) == []
