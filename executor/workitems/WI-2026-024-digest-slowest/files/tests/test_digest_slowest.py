from gh_health.digest import build_digest


def run(name, conclusion, day, minutes):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z",
            "run_started_at": f"2026-01-{day:02d}T00:00:00Z",
            "updated_at": f"2026-01-{day:02d}T00:{minutes:02d}:00Z"}


def test_digest_slowest_section_orders_by_median():
    runs = [
        run("ci", "success", 1, 1), run("ci", "success", 2, 3),
        run("docs", "success", 1, 1),
    ]
    text = build_digest(runs, "2026-W50")
    assert "## Slowest workflows" in text
    ci_line = "- ci: median 120s"
    docs_line = "- docs: median 60s"
    assert ci_line in text and docs_line in text
    assert text.index(ci_line) < text.index(docs_line)


def test_digest_slowest_caps_at_three():
    runs = [run(f"w{i}", "success", 1, i + 1) for i in range(5)]
    text = build_digest(runs, "2026-W50")
    section = text.split("## Slowest workflows")[1]
    entries = [ln for ln in section.splitlines() if ln.startswith("- ")]
    assert len(entries) == 3
    assert entries[0].startswith("- w4")


def test_digest_slowest_no_duration_data():
    text = build_digest([], "2026-W50")
    assert "## Slowest workflows" in text
    assert "No duration data." in text
