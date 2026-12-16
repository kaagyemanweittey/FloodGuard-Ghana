import streamlit as st
import pandas as pd

from risk import risk_score, classify
from db import initialise_database, save_report, get_reports

st.set_page_config(page_title="FloodGuard Ghana", page_icon="🌧️", layout="wide")
initialise_database()

st.title("🌧️ FloodGuard Ghana")
st.subheader("Community Flood Monitoring and Reporting Prototype")
st.info(
    "Demonstration prototype. Risk scores and alerts are indicative, "
    "not official flood warnings. Synthetic records are labelled as such."
)

risk_tab, report_tab, records_tab = st.tabs([
    "Risk Assessment", "Submit a Report", "View Reports"
])

with risk_tab:
    st.header("Indicative Flood-Risk Assessment")
    st.warning("Officer-only access control will be added in the authentication stage.")
    rainfall = st.slider("Rainfall indicator", 0, 100, 65)
    drainage = st.slider("Drainage condition", 0, 100, 80)
    historical = st.slider("Historical flooding indicator", 0, 100, 60)
    geographical = st.slider("Geographical vulnerability", 0, 100, 50)
    if st.button("Calculate Risk"):
        score = risk_score(rainfall, drainage, historical, geographical)
        st.metric("Indicative Risk Score", f"{score}/100")
        st.subheader(f"Risk Classification: {classify(score)}")

with report_tab:
    st.header("Submit a Community Drainage Report")
    with st.form("report_form"):
        location = st.text_input("Location", value="Deduako, Kumasi")
        issue_type = st.selectbox("Type of problem", [
            "Blocked drainage", "Overflowing drain",
            "Poor drainage condition", "Flooding incident"
        ])
        description = st.text_area("Describe the problem")
        submitted = st.form_submit_button("Submit Report")

    if submitted:
        if not location.strip() or not description.strip():
            st.error("Please complete the location and description.")
        else:
            report_id = save_report(location, issue_type, description)
            st.success(f"Report #{report_id} successfully saved for officer review.")
            st.caption("A resident report does not receive a risk score at submission.")

with records_tab:
    st.header("Submitted Community Reports")
    reports = get_reports()
    if reports:
        df = pd.DataFrame(reports)
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No reports have been submitted yet.")
