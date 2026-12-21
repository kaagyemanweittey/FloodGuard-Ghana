"""Authentication, password hashing, and session helpers."""

import bcrypt
import streamlit as st

from db_update import create_user, get_user_by_username, get_user_by_id


def hash_password(password: str) -> str:
    """Hash a plain-text password with bcrypt and return a text hash."""
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(password.encode("utf-8"), salt)
    return hashed.decode("utf-8")


def verify_password(password: str, password_hash: str) -> bool:
    """Return True if the plain password matches the stored bcrypt hash."""
    try:
        return bcrypt.checkpw(
            password.encode("utf-8"), password_hash.encode("utf-8")
        )
    except (ValueError, TypeError):
        return False


def register_resident(username, password, full_name):
    """Create a resident account. The role is hard-coded, never user-supplied."""
    username = (username or "").strip()
    full_name = (full_name or "").strip()

    if len(username) < 3:
        raise ValueError("Username must be at least 3 characters.")
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters.")
    if not full_name:
        raise ValueError("Full name is required.")
    if get_user_by_username(username):
        raise ValueError("That username is already taken.")

    return create_user(
        username, hash_password(password), full_name, role="resident"
    )


def authenticate(username, password):
    """Return the user dict if username/password are valid, otherwise None."""
    user = get_user_by_username((username or "").strip())
    if user is None:
        return None
    if not user["is_active"]:
        return None
    if not verify_password(password, user["password_hash"]):
        return None
    return user


# ---------- Session helpers ----------

def login_user(user):
    """Store only safe identity fields in the Streamlit session."""
    st.session_state["user"] = {
        "id": user["id"],
        "username": user["username"],
        "full_name": user["full_name"],
        "role": user["role"],
    }


def logout_user():
    """Remove the user from the session."""
    st.session_state.pop("user", None)


def current_user():
    """Return the session user dict, or None if not logged in."""
    return st.session_state.get("user")


def require_role(*allowed_roles):
    """Stop the page unless the logged-in user has one of the allowed roles.

    The role is re-read from the database so it can never be spoofed by
    anything kept in the browser.
    """
    session_user = current_user()
    if session_user is None:
        st.error("Please log in to continue.")
        st.stop()

    user = get_user_by_id(session_user["id"])
    if user is None or not user["is_active"]:
        logout_user()
        st.error("Your session is no longer valid. Please log in again.")
        st.stop()

    if user["role"] not in allowed_roles:
        st.error("You do not have permission to view this page.")
        st.stop()

    login_user(user)
    return user