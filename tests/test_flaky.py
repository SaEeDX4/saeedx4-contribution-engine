from gh_health.flaky import count_transitions, detect_flaky, is_flaky, outcome_sequence


def run(conclusion, created, status="completed"):
    return {"status": status, "conclusion": conclusion, "created_at": created}


def test_outcome_sequence_orders_and_filters():
    runs = [
        run("failure", "2026-01-02T00:00:00Z"),
        run("success", "2026-01-01T00:00:00Z"),
        run("cancelled", "2026-01-03T00:00:00Z"),
        run(None, "2026-01-04T00:00:00Z", status="in_progress"),
    ]
    assert outcome_sequence(runs) == ["S", "F"]


def test_count_transitions():
    assert count_transitions([]) == 0
    assert count_transitions(["S"]) == 0
    assert count_transitions(["S", "S", "F", "F", "S"]) == 2


def test_alternating_is_flaky():
    runs = [run(c, f"2026-01-0{i + 1}T00:00:00Z") for i, c in enumerate(
        ["success", "failure", "success", "failure"])]
    assert is_flaky(runs)


def test_steady_success_is_not_flaky():
    runs = [run("success", f"2026-01-0{i + 1}T00:00:00Z") for i in range(6)]
    assert not is_flaky(runs)


def test_too_few_runs_is_not_flaky():
    runs = [run(c, f"2026-01-0{i + 1}T00:00:00Z") for i, c in enumerate(
        ["success", "failure", "success"])]
    assert not is_flaky(runs)


def test_detect_flaky_groups_by_name():
    def named(name, conclusions):
        return [
            {**run(c, f"2026-01-0{i + 1}T00:00:00Z"), "name": name}
            for i, c in enumerate(conclusions)
        ]

    runs = (
        named("ci", ["success", "failure", "success", "failure"])
        + named("docs", ["success", "success", "success", "success"])
    )
    assert detect_flaky(runs) == ["ci"]
