from gh_health.flaky import flakiness_score


def run(conclusion, day):
    return {"status": "completed", "conclusion": conclusion,
            "created_at": f"2026-01-{day:02d}T00:00:00Z"}


def test_score_alternating_is_one():
    runs = [run(c, i + 1) for i, c in enumerate(["success", "failure", "success", "failure"])]
    assert flakiness_score(runs) == 1.0


def test_score_steady_is_zero():
    runs = [run("success", i + 1) for i in range(4)]
    assert flakiness_score(runs) == 0.0


def test_score_partial():
    runs = [run(c, i + 1) for i, c in enumerate(["success", "success", "failure", "failure"])]
    assert flakiness_score(runs) == 1 / 3


def test_score_insufficient_data():
    assert flakiness_score([]) == 0.0
    assert flakiness_score([run("success", 1)]) == 0.0
