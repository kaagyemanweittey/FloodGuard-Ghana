"""Adds a risk-category guide beside each officer slider.


    import risk_guide  # noqa: F401  (adds the category tables)

The bands are proposed FloodGuard operating guidelines, not official
flood-warning thresholds.
"""
import pandas as pd
import streamlit as st

CATEGORIES = ["Very Low", "Low", "Moderate", "High", "Very High"]
SCORE_RANGES = ["0–19", "20–39", "40–59", "60–79", "80–100"]

# Keys match the slider keys already used in app_update1.py
GUIDES = {
    "assess_rain": {
        "Rainfall percentile": [
            "Below 75th", "75th–89th", "90th–94th", "95th–98th",
            "99th and above"],
        "Interpretation": [
            "Normal local conditions", "Above-normal rainfall",
            "Heavy rainfall; attention",
            "Very heavy; higher flood potential",
            "Exceptional; serious potential"],
    },
    "assess_drain": {
        "Estimated obstruction": [
            "0–10%", "11–25%", "26–50%", "51–75%", "Above 75%"],
        "Interpretation": [
            "Clear; free flow", "Minor accumulation",
            "Noticeable; reduced flow", "Significant blockage",
            "Severe / near-complete blockage"],
    },
    "assess_hist": {
        "Floods in 10 years": ["0", "1", "2–3", "4–5", "6 or more"],
        "Interpretation": [
            "No verified occurrence", "Isolated occurrence",
            "Repeated flooding", "Frequent flooding",
            "Recurrent flooding"],
    },
    "assess_geo": {
        "Characteristics": [
            "Elevated; well-drained", "Elevated; limited accumulation",
            "Gentle slopes / some accumulation",
            "Low-lying / wet / near waterways",
            "Flood-prone depression / flow path"],
        "Interpretation": [
            "Low susceptibility", "Relatively low susceptibility",
            "Moderate susceptibility", "High susceptibility",
            "Very high susceptibility"],
    },
}


def band_index(score):
    """0-19 -> 0, 20-39 -> 1, 40-59 -> 2, 60-79 -> 3, 80-100 -> 4."""
    return min(int(score // 20), 4)


def show_guide(key, score):
    columns = GUIDES[key]
    table = pd.DataFrame(
        {"Score range": SCORE_RANGES, **columns},
        index=pd.Index(CATEGORIES, name="Category"),
    )
    selected = CATEGORIES[band_index(score)]

    def highlight(row):
        style = ("background-color: #ffe8a3; color: black; font-weight: bold"
                 if row.name == selected else "")
        return [style] * len(row)

    st.markdown(f"Selected: **{score}** → **{selected}**")
    st.table(table.style.apply(highlight, axis=1))


# Keep Streamlit's own slider, so reruns never wrap it twice
if not hasattr(st, "_floodguard_slider"):
    st._floodguard_slider = st.slider


def slider_with_guide(label, *args, **kwargs):
    key = kwargs.get("key")
    if key not in GUIDES:
        return st._floodguard_slider(label, *args, **kwargs)

    slider_side, guide_side = st.columns([1, 2], vertical_alignment="center")
    with slider_side:
        score = st._floodguard_slider(label, *args, **kwargs)
    with guide_side:
        show_guide(key, score)
    st.divider()
    return score


st.slider = slider_with_guide
