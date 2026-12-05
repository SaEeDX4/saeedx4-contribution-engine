from gh_health.trend import trend_label


def test_labels():
    assert trend_label(None) == "insufficient data"
    assert trend_label(0.5) == "improving"
    assert trend_label(-0.5) == "declining"
    assert trend_label(0.0) == "flat"
    assert trend_label(0.05) == "flat"
    assert trend_label(-0.05) == "flat"
    assert trend_label(0.051) == "improving"
