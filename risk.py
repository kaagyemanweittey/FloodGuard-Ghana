from config import RISK_WEIGHTS


def risk_score(rainfall, drainage, historical, geographical):

    values = [rainfall, drainage, historical, geographical]

    for value in values:
        if not isinstance(value, (int, float)):
            raise TypeError("Risk indicators must be numbers.")

        if not 0 <= value <= 100:
            raise ValueError("Risk indicators must be between 0 and 100.")

    score = (
        rainfall * RISK_WEIGHTS["rainfall"]
        + drainage * RISK_WEIGHTS["drainage"]
        + historical * RISK_WEIGHTS["historical"]
        + geographical * RISK_WEIGHTS["geographical"]
    )

    return round(score, 2)

def classify(score):

    if not isinstance(score, (int, float)):
        raise TypeError("Score must be a number.")

    if not 0 <= score <= 100:
        raise ValueError("Score must be between 0 and 100.")

    if score < 30:
        return "Low"

    elif score < 55:
        return "Moderate"

    elif score < 75:
        return "High"

    else:
        return "Critical"