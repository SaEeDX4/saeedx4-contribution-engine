from tools.check_links import broken_anchors, heading_slugs


def test_duplicate_headings_get_suffixes():
    md = "# Setup\n\n## Setup\n\n## Setup\n\n## Usage\n"
    assert heading_slugs(md) == {"setup", "setup-1", "setup-2", "usage"}


def test_distinct_headings_unchanged():
    assert heading_slugs("# Alpha\n\n## Beta\n") == {"alpha", "beta"}


def test_link_to_second_heading_resolves(tmp_path):
    (tmp_path / "guide.md").write_text("# Setup\n\n## Setup\n")
    (tmp_path / "doc.md").write_text("[second](guide.md#setup-1)\n")
    assert broken_anchors(tmp_path) == []


def test_link_past_last_duplicate_flagged(tmp_path):
    (tmp_path / "guide.md").write_text("# Setup\n\n## Setup\n")
    (tmp_path / "doc.md").write_text("[third](guide.md#setup-2)\n")
    assert broken_anchors(tmp_path) == [
        (tmp_path / "doc.md", "guide.md#setup-2")]
