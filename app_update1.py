import streamlit as st
import pandas as pd
import risk_guide # noqa: F401  (adds the category tables)

from auth import (
    authenticate, register_resident, login_user, logout_user,
    current_user, require_role, hash_password,
)
from risk import risk_score, classify
from alerts import build_alert_from_assessment
from db_update import (
    initialise_database, save_report, get_reports,
    create_user, list_users,
    get_location_id, save_risk_assessment, create_alert,
    get_active_alerts, get_all_alerts, deactivate_alert,
)

st.set_page_config(page_title="FloodGuard Ghana", page_icon="🌧️", layout="wide")
initialise_database()


# ---------- Login / Register page ----------

def login_page():
    if current_user():
        st.rerun()

    st.title("🌧️ FloodGuard Ghana")
    st.subheader("Community Flood Monitoring and Reporting Prototype")
    st.info(
        "Demonstration prototype. Risk scores and alerts are indicative, "
        "not official flood warnings. Synthetic records are labelled as such."
    )

    login_tab, register_tab = st.tabs(["Log in", "Register as resident"])

    with login_tab:
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in")

        if submitted:
            user = authenticate(username, password)
            if user is None:
                st.error("Invalid username or password.")
            else:
                login_user(user)
                st.rerun()

    with register_tab:
        with st.form("register_form"):
            new_username = st.text_input("Choose a username")
            new_full_name = st.text_input("Full name")
            new_password = st.text_input(
                "Password (min 8 characters)", type="password"
            )
            confirm = st.text_input("Confirm password", type="password")
            submitted = st.form_submit_button("Create resident account")

        if submitted:
            if new_password != confirm:
                st.error("Passwords do not match.")
            else:
                try:
                    register_resident(new_username, new_password, new_full_name)
                    st.success("Account created. You can now log in.")
                except ValueError as exc:
                    st.error(str(exc))


# ---------- Resident dashboard ----------

def resident_dashboard():
    user = require_role("resident")

    st.title("🏠 Resident Dashboard")
    st.caption(f"Logged in as {user['full_name']} ({user['username']})")

    if st.button("Log out"):
        logout_user()
        st.rerun()

    st.header("Current flood alerts")
    alerts = get_active_alerts()
    if alerts:
        for alert in alerts:
            st.warning(
                f"**{alert['severity']} — {alert['title']}**  \n{alert['message']}"
            )
    else:
        st.info("No active flood alerts right now.")

    st.header("Submit a community drainage report")
    with st.form("report_form"):
        location = st.text_input("Location", value="Deduako, Kumasi")
        issue_type = st.selectbox("Type of problem", [
            "Blocked drainage", "Overflowing drain",
            "Poor drainage condition", "Flooding incident",
        ])
        description = st.text_area("Describe the problem")
        submitted = st.form_submit_button("Submit Report")

    if submitted:
        if not location.strip() or not description.strip():
            st.error("Please complete the location and description.")
        else:
            report_id = save_report(location, issue_type, description)
            st.success(f"Report #{report_id} saved for officer review.")


# ---------- Officer dashboard ----------

def officer_dashboard():
    user = require_role("officer", "admin")

    st.title("🛡️ Officer Dashboard")
    st.caption(f"Logged in as {user['full_name']} ({user['role']})")

    if st.button("Log out"):
        logout_user()
        st.rerun()

    assess_tab, alerts_tab, reports_tab = st.tabs(
        ["Risk assessment", "Issued alerts", "Community reports"]
    )

    with assess_tab:
        st.subheader("Indicative flood-risk assessment")

        location_name = st.text_input(
            "Location", value="Deduako, Kumasi", key="assess_location"
        )
        rainfall = st.slider("Rainfall indicator", 0, 100, 65, key="assess_rain")
        drainage = st.slider("Drainage condition", 0, 100, 80, key="assess_drain")
        historical = st.slider(
            "Historical flooding indicator", 0, 100, 60, key="assess_hist"
        )
        geographical = st.slider(
            "Geographical vulnerability", 0, 100, 50, key="assess_geo"
        )

        if st.button("Calculate risk", key="calc_risk"):
            score = risk_score(rainfall, drainage, historical, geographical)
            level = classify(score)
            st.session_state["assessment"] = {
                "location_name": location_name,
                "rainfall": rainfall,
                "drainage": drainage,
                "historical": historical,
                "geographical": geographical,
                "score": score,
                "level": level,
            }

        assessment = st.session_state.get("assessment")
        if assessment:
            st.metric("Indicative risk score", f"{assessment['score']}/100")
            st.subheader(f"Classification: {assessment['level']}")

            suggestion = build_alert_from_assessment(
                assessment["score"], assessment["level"],
                assessment["location_name"],
            )
            st.info(
                f"Suggested alert — **{suggestion['title']}**: "
                f"{suggestion['message']}"
            )

            if st.button("Save assessment and issue alert", key="issue_alert"):
                assessment_id = save_risk_assessment(
                    None,
                    user["id"],
                    assessment["rainfall"],
                    assessment["drainage"],
                    assessment["historical"],
                    assessment["geographical"],
                    assessment["score"],
                    assessment["level"],
                )
                location_id = get_location_id(assessment["location_name"])
                alert_id = create_alert(
                    suggestion["title"],
                    suggestion["message"],
                    suggestion["severity"],
                    location_id=location_id,
                    risk_assessment_id=assessment_id,
                    issued_by=user["id"],
                )
                st.success(f"Assessment saved and alert #{alert_id} issued.")
                st.session_state.pop("assessment", None)
                st.rerun()

    with alerts_tab:
        st.subheader("Issued alerts")

        alerts = get_all_alerts()
        if not alerts:
            st.info("No alerts have been issued yet.")
        else:
            for alert in alerts:
                status = "Active" if alert["is_active"] else "Inactive"
                st.markdown(
                    f"**#{alert['id']} — {alert['severity']} — "
                    f"{alert['title']}** ({status})"
                )
                st.write(alert["message"])
                st.caption(
                    f"Location: {alert['location_name'] or 'Unspecified'} · "
                    f"Issued by: {alert['issued_by_name'] or 'System'}"
                )

                if alert["is_active"]:
                    if st.button("Deactivate", key=f"deactivate_{alert['id']}"):
                        deactivate_alert(alert["id"])
                        st.rerun()

                st.divider()

    with reports_tab:
        st.subheader("Submitted community reports")
        reports = get_reports()
        if reports:
            st.dataframe(
                pd.DataFrame(reports),
                use_container_width=True,
                hide_index=True,
            )
        else:
            st.info("No reports have been submitted yet.")


# ---------- Admin page ----------

def admin_page():
    user = require_role("admin")

    st.title("⚙️ Administrator")
    st.caption(f"Logged in as {user['full_name']}")

    if st.button("Log out"):
        logout_user()
        st.rerun()

    st.header("Create officer account")
    with st.form("create_officer_form"):
        officer_username = st.text_input("Officer username")
        officer_full_name = st.text_input("Officer full name")
        officer_password = st.text_input(
            "Temporary password (min 8 characters)", type="password"
        )
        submitted = st.form_submit_button("Create officer")

    if submitted:
        if len(officer_password) < 8:
            st.error("Password must be at least 8 characters.")
        else:
            try:
                create_user(
                    officer_username,
                    hash_password(officer_password),
                    officer_full_name,
                    role="officer",
                )
                st.success(f"Officer '{officer_username}' created.")
            except ValueError as exc:
                st.error(str(exc))

    st.header("All users")
    st.dataframe(
        pd.DataFrame(list_users()),
        use_container_width=True,
        hide_index=True,
    )


# ---------- Navigation ----------

def main():
    user = current_user()

    if user is None:
        pages = [
            st.Page(login_page, title="Login / Register",
                    url_path="login", icon="🔐"),
        ]
    else:
        pages = []
        if user["role"] == "resident":
            pages.append(st.Page(
                resident_dashboard, title="Resident Dashboard",
                url_path="resident", icon="🏠",
            ))
        if user["role"] in ("officer", "admin"):
            pages.append(st.Page(
                officer_dashboard, title="Officer Dashboard",
                url_path="officer", icon="🛡️",
            ))
        if user["role"] == "admin":
            pages.append(st.Page(
                admin_page, title="Admin", url_path="admin", icon="⚙️",
            ))

    nav = st.navigation(pages)
    nav.run()


if __name__ == "__main__":
    main()