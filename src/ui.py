"""Streamlit helpers shared by every page: cached services, the login guard and the sidebar."""
import streamlit as st

from src import config
from src.services import AppServices, build_services

SESSION_USER = "user"     # key in st.session_state holding {"id", "username", "role"}


@st.cache_resource
def get_services() -> AppServices:
    """Built once per server process, not on every rerun.

    Streamlit reruns the whole script after every click; without the cache the
    CSV would be re-read and the schema re-checked each time.
    """
    return build_services(config.DB_PATH, config.DATA_PATH, config.BCRYPT_ROUNDS)


def current_user() -> dict | None:
    return st.session_state.get(SESSION_USER)


def log_in(user) -> None:
    # Only id, name and role are kept in the session: never the password or its hash.
    st.session_state[SESSION_USER] = {"id": user.id, "username": user.username, "role": user.role}


def log_out() -> None:
    st.session_state.pop(SESSION_USER, None)


def require_login() -> dict:
    """Call at the top of every protected page.

    st.stop() ends this run of the script immediately, so nothing below the
    guard (data, charts, forms) is ever sent to a logged-out browser.
    """
    user = current_user()
    if user is None:
        st.warning("Please log in on the Home page to view this page.")
        st.page_link("Home.py", label="Go to login", icon="🔐")
        st.stop()
    render_sidebar(user)
    return user


def render_sidebar(user: dict) -> None:
    with st.sidebar:
        st.markdown(f"Signed in as **{user['username']}** ({user['role']})")
        if st.button("Log out", use_container_width=True):
            log_out()
            st.rerun()
