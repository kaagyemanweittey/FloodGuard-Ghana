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
        officer_password = st.text_input("Temporary password (min 8 characters)",
                                         type="password")
        submitted = st.form_submit_button("Create officer")

    if submitted:
        if len(officer_password) < 8:
            st.error("Password must be at least 8 characters.")
        else:
            try:
                # Role is hard-coded here too; the admin chooses "officer"
                # by using this form, not by editing a role field in the browser.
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
    st.dataframe(pd.DataFrame(list_users()), use_container_width=True, hide_index=True)