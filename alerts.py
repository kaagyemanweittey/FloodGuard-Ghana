"""Build alert text from flood-risk assessment results."""

ALERT_TEMPLATES = {
    "Low": (
        "Flood watch",
        "Low flood risk reported for {location}. Continue to monitor conditions.",
    ),
    "Moderate": (
        "Flood advisory",
        "Moderate flood risk reported for {location}. Clear drains and be prepared.",
    ),
    "High": (
        "Flood warning",
        "High flood risk reported for {location}. Avoid low-lying areas and prepare to move.",
    ),
    "Critical": (
        "Flood emergency",
        "Critical flood risk reported for {location}. Move to higher ground and follow official instructions.",
    ),
}


def build_alert_from_assessment(score, level, location_name):
    """Return suggested alert fields for a given risk level."""
    if level not in ALERT_TEMPLATES:
        raise ValueError("Unknown risk level.")

    title, template = ALERT_TEMPLATES[level]
    return {
        "title": title,
        "message": template.format(location=location_name or "the selected location"),
        "severity": level,
    }