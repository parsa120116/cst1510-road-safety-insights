"""Protected account page: change password."""
import streamlit as st

from src.ui import get_services, require_login

st.set_page_config(page_title="My account - Road Safety Insights", page_icon="👤")
user = require_login()
services = get_services()

st.title("👤 My account")
st.write(f"Username: **{user['username']}**  |  Role: **{user['role']}**")

st.subheader("Change password")
with st.form("password_form", clear_on_submit=True):
    current = st.text_input("Current password", type="password")
    new = st.text_input("New password", type="password")
    confirm = st.text_input("Confirm new password", type="password")
    submitted = st.form_submit_button("Change password")
if submitted:
    account = services.users.get_by_id(user["id"])   # fetch the hash from the DB, it is not in the session
    result = services.auth.change_password(account, current, new, confirm)
    (st.success if result.ok else st.error)(result.message)
