import json

from tools.check_links import main


def test_main_json_reports_broken(tmp_path, capsys):
    doc = tmp_path / "a.md"
    doc.write_text("[gone](missing.md) and [ok](#a)\n\n# A\n")
    assert main([str(tmp_path), "--format", "json"]) == 1
    payload = json.loads(capsys.readouterr().out)
    assert payload["ok"] is False
    assert payload["broken_links"] == [{"file": str(doc), "target": "missing.md"}]
    assert payload["broken_anchors"] == []


def test_main_json_ok(tmp_path, capsys):
    (tmp_path / "a.md").write_text("# A\n\n[ok](#a)\n")
    assert main([str(tmp_path), "--format", "json"]) == 0
    payload = json.loads(capsys.readouterr().out)
    assert payload == {"broken_links": [], "broken_anchors": [], "ok": True}


def test_main_bad_format(tmp_path):
    assert main([str(tmp_path), "--format", "yaml"]) == 2
