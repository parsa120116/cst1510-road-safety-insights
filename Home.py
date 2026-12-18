"""Road Safety Insights - home page with login and registration.

Run with:  streamlit run Home.py
"""
import streamlit as st

from src.ui import current_user, get_services, log_in, render_sidebar

st.set_page_config(page_title="Road Safety Insights", page_icon="🚦", layout="wide")

services = get_services()
st.title("🚦 Road Safety Insights")
st.caption("Police-reported road collisions in Great Britain, 2025 (Department for Transport open data).")

user = current_user()

if user:
    render_sidebar(user)
    st.success(f"You are logged in as **{user['username']}**.")
    st.markdown("Use the pages below (or the sidebar) to explore and manage the data.")
    col1, col2, col3 = st.columns(3)
    col1.page_link("pages/1_Dashboard.py", label="Dashboard", icon="📊")
    col2.page_link("pages/2_Manage_Collisions.py", label="Manage collisions", icon="🗂️")
    col3.page_link("pages/3_Account.py", label="My account", icon="👤")
    st.metric("Collisions in the database", f"{services.collisions.count():,}")
else:
    st.info("Log in or create an account to open the dashboard.")
    login_tab, register_tab = st.tabs(["Log in", "Register"])

    with login_tab:
        # st.form groups the inputs so the script reruns once on submit, not on every keystroke.
        with st.form("login_form"):
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Log in", type="primary")
        if submitted:
            result = services.auth.login(username, password)
            if result.ok:
                log_in(result.user)
                st.rerun()          # rerun so the page redraws in the logged-in state
            else:
                st.error(result.message)

    with register_tab:
        with st.form("register_form", clear_on_submit=False):
            new_username = st.text_input("Choose a username")
            new_password = st.text_input("Password", type="password",
                                         help="At least 8 characters with upper case, lower case and a digit.")
            confirm = st.text_input("Confirm password", type="password")
            created = st.form_submit_button("Create account")
        if created:
            result = services.auth.register(new_username, new_password, confirm)
            (st.success if result.ok else st.error)(result.message)
