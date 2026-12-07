from gh_health.flaky import flaky_scores


def run(name, conclusion, day):
    return {"name": name, "status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z"}


def test_scores_alternating_and_steady():
    runs = [run("ci", c, i + 1) for i, c in enumerate(
        ["success", "failure", "success", "failure"])]
    runs += [run("docs", "success", i + 1) for i in range(4)]
    assert flaky_scores(runs) == {"ci": 1.0, "docs": 0.0}


def test_scores_partial():
    runs = [run("ci", c, i + 1) for i, c in enumerate(
        ["success", "success", "failure", "failure"])]
    assert flaky_scores(runs) == {"ci": 1 / 3}


def test_scores_omit_insufficient_data():
    runs = [run("once", "success", 1)]
    runs += [run("ci", c, i + 1) for i, c in enumerate(["success", "failure"])]
    assert flaky_scores(runs) == {"ci": 1.0}


def test_scores_empty():
    assert flaky_scores([]) == {}
