from tools.check_links import (
    broken_anchors,
    broken_links,
    local_targets,
    reference_targets,
)


def test_angle_bracket_target_with_space():
    assert local_targets("[x](<my file.md>)") == ["my file.md"]


def test_angle_bracket_link_resolves_on_disk(tmp_path):
    (tmp_path / "my file.md").write_text("# Hi\n")
    (tmp_path / "doc.md").write_text("[x](<my file.md>) [y](<gone file.md>)\n")
    assert broken_links(tmp_path) == [(tmp_path / "doc.md", "gone file.md")]


def test_single_quoted_and_paren_titles():
    md = "[a](a.md 'a title') [b](b.md (a title)) [c](c.md \"a title\")"
    assert local_targets(md) == ["a.md", "b.md", "c.md"]


def test_angle_bracket_fragment_resolves(tmp_path):
    (tmp_path / "guide.md").write_text("## Setup\n")
    (tmp_path / "doc.md").write_text("[x](<guide.md#setup>) [y](<guide.md#gone>)\n")
    assert broken_anchors(tmp_path) == [
        (tmp_path / "doc.md", "<guide.md#gone>")]


def test_reference_definition_angle_target():
    assert reference_targets("[g]: <my guide.md>\n") == ["my guide.md"]


def test_plain_links_unchanged():
    assert local_targets("[a](a.md) [b](#frag) [c](https://example.com)") == ["a.md"]
