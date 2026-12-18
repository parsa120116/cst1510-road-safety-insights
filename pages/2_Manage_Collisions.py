"""Protected CRUD page: search, add, edit and delete collision records."""
from datetime import date

import pandas as pd
import streamlit as st

from src import codes
from src.models import Collision
from src.repositories import DuplicateError
from src.ui import get_services, require_login

st.set_page_config(page_title="Manage collisions - Road Safety Insights", page_icon="🗂️", layout="wide")
user = require_login()
services = get_services()
repo = services.collisions

st.title("🗂️ Manage collisions")
if "flash" in st.session_state:
    st.success(st.session_state.pop("flash"))


def code_select(label: str, table: dict, current: int, key: str) -> int:
    """Selectbox that shows readable labels but returns the DfT numeric code."""
    choices = dict(table)
    # Keep a code that is not in the lookup (e.g. -1 = missing in the DfT data) as its own option,
    # otherwise saving an unrelated edit would silently change it to the first option.
    if current not in choices:
        choices[current] = "Unknown / missing"
    options = list(choices)
    return st.selectbox(label, options, index=options.index(current),
                        format_func=lambda c: f"{c} - {choices[c]}", key=key)


def collision_form(prefix: str, existing: Collision | None = None) -> Collision | None:
    """Draw the form fields and return a Collision built from them when submitted."""
    c = existing
    with st.form(f"{prefix}_form"):
        a, b, d = st.columns(3)
        ref = a.text_input("Collision reference", value=c.collision_ref if c else "", disabled=bool(c),
                           key=f"{prefix}_ref")
        when = b.date_input("Date", value=c.collision_date if c else date.today(), max_value=date.today(),
                            key=f"{prefix}_date")
        time_text = d.text_input("Time (HH:MM)", value=c.time if c else "12:00", key=f"{prefix}_time")
        a, b, d = st.columns(3)
        severity = code_select("Severity", codes.SEVERITY, c.severity if c else 3, f"{prefix}_sev")
        speed = a.selectbox("Speed limit", codes.VALID_SPEED_LIMITS,
                            index=codes.VALID_SPEED_LIMITS.index(c.speed_limit) if c else 1, key=f"{prefix}_speed")
        # No upper limit: real records exist with more than 100 casualties, and a maximum below the stored
        # value makes Streamlit raise an error when that record is opened for editing.
        vehicles = b.number_input("Vehicles", min_value=1, value=c.number_of_vehicles if c else 1, key=f"{prefix}_veh")
        casualties = d.number_input("Casualties", min_value=1, value=c.number_of_casualties if c else 1,
                                    key=f"{prefix}_cas")
        a, b = st.columns(2)
        with a:
            road = code_select("Road type", codes.ROAD_TYPE, c.road_type if c else 6, f"{prefix}_road")
            light = code_select("Light", codes.LIGHT_CONDITIONS, c.light_conditions if c else 1, f"{prefix}_light")
        with b:
            weather = code_select("Weather", codes.WEATHER_CONDITIONS, c.weather_conditions if c else 1,
                                  f"{prefix}_weather")
            surface = code_select("Road surface", codes.ROAD_SURFACE, c.road_surface_conditions if c else 1,
                                  f"{prefix}_surface")
        area = code_select("Area", codes.URBAN_RURAL, c.urban_or_rural if c else 1, f"{prefix}_area")
        notes = st.text_area("Notes", value=c.notes if c else "", max_chars=500, key=f"{prefix}_notes")
        submitted = st.form_submit_button("Save", type="primary")

    if not submitted:
        return None
    return Collision(
        id=c.id if c else None,
        collision_ref=ref.strip(), collision_date=when, time=time_text.strip(),
        day_of_week=(when.isoweekday() % 7) + 1,      # DfT: 1 = Sunday ... 7 = Saturday
        severity=severity, number_of_vehicles=int(vehicles), number_of_casualties=int(casualties),
        speed_limit=speed, road_type=road, light_conditions=light, weather_conditions=weather,
        road_surface_conditions=surface, urban_or_rural=area,
        latitude=c.latitude if c else None, longitude=c.longitude if c else None,
        police_force=c.police_force if c else codes.MISSING_CODE, notes=notes.strip(),
    )


# ---------------------------------------------------------------- Read
st.subheader("Search")
f1, f2, f3 = st.columns(3)
sev_filter = f1.selectbox("Severity", [None, 1, 2, 3],
                          format_func=lambda v: "All" if v is None else codes.SEVERITY[v])
speed_filter = f2.selectbox("Speed limit", [None, *codes.VALID_SPEED_LIMITS],
                            format_func=lambda v: "All" if v is None else f"{v} mph")
ref_filter = f3.text_input("Reference contains")
results = repo.search(severity=sev_filter, speed_limit=speed_filter, ref_contains=ref_filter.strip(), limit=200)
st.caption(f"Showing {len(results)} most recent matching collisions (max 200) of {repo.count():,} in total.")
st.dataframe(pd.DataFrame([{
    "id": r.id, "reference": r.collision_ref, "date": r.collision_date, "time": r.time,
    "severity": r.severity_label, "speed limit": r.speed_limit, "casualties": r.number_of_casualties,
    "notes": r.notes,
} for r in results]), hide_index=True, use_container_width=True)

create_tab, update_tab, delete_tab = st.tabs(["➕ Add", "✏️ Edit", "🗑️ Delete"])

# ---------------------------------------------------------------- Create
with create_tab:
    new = collision_form("create")
    if new:
        try:
            repo.add(new, created_by=user["id"])
            # Rerun so the search table above (already drawn in this run) includes the new row.
            st.session_state["flash"] = f"Collision {new.collision_ref} added (id {new.id})."
            st.rerun()
        except (ValueError, DuplicateError) as exc:
            st.error(str(exc))

# ---------------------------------------------------------------- Update
with update_tab:
    edit_id = st.number_input("Collision id to edit", min_value=1, step=1, key="edit_id")
    existing = repo.get(int(edit_id))
    if existing is None:
        st.info("No collision with that id.")
    else:
        # The id is part of the key so the form refills when a different record is chosen.
        changed = collision_form(f"update{existing.id}", existing)
        if changed:
            try:
                repo.update(changed)
                st.session_state["flash"] = f"Collision {changed.collision_ref} updated."
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))

# ---------------------------------------------------------------- Delete
with delete_tab:
    delete_id = st.number_input("Collision id to delete", min_value=1, step=1, key="delete_id")
    target = repo.get(int(delete_id))
    if target is None:
        st.info("No collision with that id.")
    else:
        st.write(f"**{target.collision_ref}** - {target.collision_date} - {target.severity_label}")
        allowed = user["role"] == "admin" or repo.created_by(target.id) == user["id"]
        if not allowed:
            st.warning("Only an admin or the user who added this record can delete it.")
        # A checkbox first, so one accidental click cannot delete a record.
        sure = st.checkbox("I understand this cannot be undone", disabled=not allowed)
        if st.button("Delete", type="primary", disabled=not (allowed and sure)):
            if repo.delete(target.id):
                # Keep the message in session_state so it survives the rerun below.
                st.session_state["flash"] = f"Collision {target.collision_ref} deleted."
                st.rerun()
