from tools.check_links import broken_anchors


def test_percent_encoded_fragment_resolves(tmp_path):
    (tmp_path / "guide.md").write_text("## Café Menu\n")
    (tmp_path / "doc.md").write_text("[menu](guide.md#caf%C3%A9-menu)\n")
    assert broken_anchors(tmp_path) == []


def test_encoded_hyphen_fragment_resolves(tmp_path):
    (tmp_path / "guide.md").write_text("## Getting Started\n")
    (tmp_path / "doc.md").write_text("[x](guide.md#getting%2Dstarted)\n")
    assert broken_anchors(tmp_path) == []


def test_encoded_broken_fragment_still_flagged(tmp_path):
    (tmp_path / "guide.md").write_text("## Café Menu\n")
    (tmp_path / "doc.md").write_text("[x](guide.md#caf%C3%A9-closed)\n")
    assert broken_anchors(tmp_path) == [
        (tmp_path / "doc.md", "guide.md#caf%C3%A9-closed")]


def test_plain_fragment_unchanged(tmp_path):
    (tmp_path / "guide.md").write_text("## Setup\n")
    (tmp_path / "doc.md").write_text("[x](guide.md#setup) [y](guide.md#gone)\n")
    assert broken_anchors(tmp_path) == [(tmp_path / "doc.md", "guide.md#gone")]
