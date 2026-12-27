from risk import risk_score, classify


def test_risk_score():
    assert risk_score(65, 80, 60, 50) == 65.5


def test_classification_boundaries():

    assert classify(29.9) == "Low"
    assert classify(30) == "Moderate"

    assert classify(54.9) == "Moderate"
    assert classify(55) == "High"

    assert classify(74.9) == "High"
    assert classify(75) == "Critical"

    import pytest
from risk import risk_score, classify


def test_invalid_risk_indicator():
    with pytest.raises(ValueError):
        risk_score(120, 80, 60, 50)


def test_invalid_risk_category():
    with pytest.raises(ValueError):
        classify(150)