from gh_health.trend import success_trend


def run(name, conclusion, day):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z"}


def series(name, conclusions):
    return [run(name, c, i + 1) for i, c in enumerate(conclusions)]


def test_improving_trend():
    runs = series("ci", ["failure"] * 5 + ["success"] * 5)
    assert success_trend(runs)["ci"] == 1.0


def test_declining_trend():
    runs = series("ci", ["success"] * 5 + ["failure"] * 5)
    assert success_trend(runs)["ci"] == -1.0


def test_flat_trend():
    half = ["success", "success", "success", "failure", "failure"]
    runs = series("ci", half + half)
    assert success_trend(runs)["ci"] == 0.0


def test_insufficient_history_is_none():
    runs = series("ci", ["success"] * 6)
    assert success_trend(runs)["ci"] is None


def test_cancelled_runs_do_not_count():
    runs = series("ci", ["success"] * 5 + ["failure"] * 5)
    runs.append(run("ci", "cancelled", 11))
    assert success_trend(runs)["ci"] == -1.0
