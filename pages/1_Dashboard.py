"""Protected dashboard: key metrics and charts about collision severity."""
import plotly.express as px
import streamlit as st

from src import codes
from src.analytics import CollisionAnalytics
from src.ui import get_services, require_login

st.set_page_config(page_title="Dashboard - Road Safety Insights", page_icon="📊", layout="wide")
user = require_login()          # stops here for logged-out visitors
services = get_services()

SEVERITY_COLOURS = {"Fatal": "#b2182b", "Serious": "#ef8a62", "Slight": "#67a9cf"}

st.title("📊 Collision dashboard")

# Read fresh from SQLite on every rerun so edits made on the Manage page show up immediately.
analytics = CollisionAnalytics(services.collisions.all())
if analytics.is_empty:
    st.info("There are no collisions in the database yet.")
    st.stop()

with st.sidebar:
    st.header("Filters")
    speed_choice = st.multiselect("Speed limit (mph)", codes.VALID_SPEED_LIMITS)
    area_choice = st.multiselect("Area", ["Urban", "Rural"])
view = analytics.filtered(speed_choice, area_choice)
if view.is_empty:
    st.warning("No collisions match these filters.")
    st.stop()

summary = view.summary()
m1, m2, m3, m4 = st.columns(4)
m1.metric("Collisions", f"{summary.total:,}")
m2.metric("Casualties", f"{summary.casualties:,}")
m3.metric("Fatal collisions", f"{summary.fatal:,}", help="Severity code 1")
m4.metric("Fatal rate", f"{summary.fatal_rate:.2%}",
          help="Share of collisions where at least one person died within 30 days.")

left, right = st.columns(2)
with left:
    st.subheader("Fatal rate by speed limit")
    by_speed = view.fatal_rate_by("speed_limit").sort_values("speed_limit")
    fig = px.bar(by_speed, x="speed_limit", y="fatal_rate_pct", text="fatal_rate_pct",
                 labels={"speed_limit": "Speed limit (mph)", "fatal_rate_pct": "Fatal collisions (%)"},
                 hover_data=["collisions", "fatal"])
    fig.update_xaxes(type="category")
    st.plotly_chart(fig, use_container_width=True)
    st.caption("Higher-speed roads have far fewer collisions, but a much larger share of them are fatal.")

with right:
    st.subheader("Collisions by severity")
    fig = px.bar(view.severity_counts(), x="severity", y="collisions", color="severity",
                 color_discrete_map=SEVERITY_COLOURS, text="collisions")
    fig.update_layout(showlegend=False)
    st.plotly_chart(fig, use_container_width=True)
    st.caption(f"Killed or seriously injured (KSI): {summary.killed_or_seriously_injured_rate:.1%} of collisions.")

left, right = st.columns(2)
with left:
    st.subheader("Fatal rate by light conditions")
    by_light = view.fatal_rate_by("light")
    fig = px.bar(by_light, x="fatal_rate_pct", y="light", orientation="h",
                 labels={"fatal_rate_pct": "Fatal collisions (%)", "light": ""}, hover_data=["collisions"])
    st.plotly_chart(fig, use_container_width=True)
with right:
    st.subheader("Collisions by hour of day")
    fig = px.line(view.by_hour(), x="hour", y="collisions", color="severity_label",
                  color_discrete_map=SEVERITY_COLOURS, labels={"severity_label": "Severity"})
    st.plotly_chart(fig, use_container_width=True)

with st.expander("Map of collisions"):
    st.map(view.map_points(), latitude="lat", longitude="lon", size=20)

with st.expander("Data quality report (CSV import)"):
    report = services.load_report
    st.write(f"Rows read: {report.rows_read:,} | kept: {report.rows_kept:,} | dropped: {report.rows_dropped:,}")
    if report.reasons:
        st.json(report.reasons)
    else:
        st.caption("No rows were dropped (or the database was already seeded before this run).")
