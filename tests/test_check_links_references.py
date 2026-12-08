from tools.check_links import broken_links, reference_targets


def test_reference_targets_extraction():
    md = (
        "[guide]: docs/guide.md\n"
        "[site]: https://example.com/x\n"
        "[top]: #top\n"
        "[^1]: a footnote, not a link\n"
        "See the [guide][guide] and [site][site].\n"
    )
    assert reference_targets(md) == ["docs/guide.md"]


def test_broken_links_flags_missing_reference_target(tmp_path):
    (tmp_path / "doc.md").write_text("[guide]: missing.md\n\nSee [guide].\n")
    assert broken_links(tmp_path) == [(tmp_path / "doc.md", "missing.md")]


def test_broken_links_reference_target_resolves(tmp_path):
    (tmp_path / "real.md").write_text("# real\n")
    (tmp_path / "doc.md").write_text("[guide]: real.md\n\nSee [guide].\n")
    assert broken_links(tmp_path) == []


def test_broken_links_inline_still_first(tmp_path):
    (tmp_path / "doc.md").write_text(
        "[missing](gone.md)\n\n[guide]: also-gone.md\n")
    assert broken_links(tmp_path) == [
        (tmp_path / "doc.md", "gone.md"),
        (tmp_path / "doc.md", "also-gone.md"),
    ]
