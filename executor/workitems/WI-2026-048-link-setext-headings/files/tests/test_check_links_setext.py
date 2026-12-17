from tools.check_links import broken_anchors, heading_slugs


def test_setext_headings_get_slugs():
    md = "Title\n=====\n\nSection One\n-----------\n"
    assert heading_slugs(md) == {"title", "section-one"}


def test_setext_and_atx_duplicates_interleave():
    md = "Setup\n=====\n\n## Setup\n\nSetup\n-----\n"
    assert heading_slugs(md) == {"setup", "setup-1", "setup-2"}


def test_link_to_setext_heading_resolves(tmp_path):
    (tmp_path / "guide.md").write_text("Getting Started\n===============\n")
    (tmp_path / "doc.md").write_text("[start](guide.md#getting-started)\n")
    assert broken_anchors(tmp_path) == []


def test_front_matter_is_not_a_heading():
    md = "---\ntitle: My Page\n---\n\n# Real\n"
    assert heading_slugs(md) == {"real"}


def test_table_and_rule_are_not_headings():
    md = "| A | B |\n|---|---|\n\ntext\n\n---\n\n# Real\n"
    assert heading_slugs(md) == {"real"}
