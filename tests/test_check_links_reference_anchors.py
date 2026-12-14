from tools.check_links import broken_anchors


def test_reference_anchor_missing_heading_flagged(tmp_path):
    (tmp_path / "guide.md").write_text("# Setup\n")
    (tmp_path / "doc.md").write_text(
        "[install]: guide.md#install\n\nSee [install].\n")
    assert broken_anchors(tmp_path) == [
        (tmp_path / "doc.md", "guide.md#install")]


def test_reference_anchor_existing_heading_ok(tmp_path):
    (tmp_path / "guide.md").write_text("# Setup\n")
    (tmp_path / "doc.md").write_text(
        "[setup]: guide.md#setup\n\nSee [setup].\n")
    assert broken_anchors(tmp_path) == []


def test_reference_anchor_same_file(tmp_path):
    (tmp_path / "doc.md").write_text(
        "# Top\n\n[missing]: #nowhere\n\nSee [missing].\n")
    assert broken_anchors(tmp_path) == [(tmp_path / "doc.md", "#nowhere")]


def test_reference_anchor_external_ignored(tmp_path):
    (tmp_path / "doc.md").write_text(
        "[site]: https://example.com/page#frag\n\nSee [site].\n")
    assert broken_anchors(tmp_path) == []
