from gh_health.report import render_markdown, summarize_runs


def _run(name):
    return {"name": name, "status": "completed", "conclusion": "success",
            "run_started_at": "2026-01-01T00:00:00Z",
            "updated_at": "2026-01-01T00:01:00Z"}


def test_pipe_in_name_escaped_in_both_tables():
    out = render_markdown(summarize_runs([_run("ci | nightly")]))
    assert out.count("| ci \\| nightly |") == 2  # health + duration table
    assert "| ci | nightly |" not in out


def test_newline_in_name_flattened():
    out = render_markdown(summarize_runs([_run("ci\nnightly")]))
    assert "| ci nightly | 1 |" in out


def test_plain_name_unchanged():
    out = render_markdown(summarize_runs([_run("ci")]))
    assert "| ci | 1 | 1 | 0 | 0 | 0 | 100% |" in out
    assert "| ci | 60s |" in out
