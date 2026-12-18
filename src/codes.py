"""Lookup tables for the numeric codes used in the DfT collision data.

The DfT publishes every categorical variable as a number (for example
weather_conditions = 2 means "Raining no high winds"). The meanings come from
the DfT Road Safety data guide that is published with the data. -1 always
means "data missing or out of range".
"""

MISSING_CODE = -1

SEVERITY = {1: "Fatal", 2: "Serious", 3: "Slight"}

DAY_OF_WEEK = {
    1: "Sunday", 2: "Monday", 3: "Tuesday", 4: "Wednesday",
    5: "Thursday", 6: "Friday", 7: "Saturday",
}

ROAD_TYPE = {
    1: "Roundabout", 2: "One way street", 3: "Dual carriageway",
    6: "Single carriageway", 7: "Slip road", 9: "Unknown", 12: "One way street/Slip road",
}

LIGHT_CONDITIONS = {
    1: "Daylight", 4: "Darkness - lights lit", 5: "Darkness - lights unlit",
    6: "Darkness - no lighting", 7: "Darkness - lighting unknown",
}

WEATHER_CONDITIONS = {
    1: "Fine no high winds", 2: "Raining no high winds", 3: "Snowing no high winds",
    4: "Fine + high winds", 5: "Raining + high winds", 6: "Snowing + high winds",
    7: "Fog or mist", 8: "Other", 9: "Unknown",
}

ROAD_SURFACE = {
    1: "Dry", 2: "Wet or damp", 3: "Snow", 4: "Frost or ice",
    5: "Flood over 3cm deep", 6: "Oil or diesel", 7: "Mud", 9: "Unknown",
}

URBAN_RURAL = {1: "Urban", 2: "Rural", 3: "Unallocated"}

# Speed limits that actually exist on UK roads (mph). Anything else is treated as invalid.
VALID_SPEED_LIMITS = (20, 30, 40, 50, 60, 70)


def describe(code: int, table: dict) -> str:
    """Turn a numeric code into readable text; unknown or missing codes become 'Unknown'."""
    return table.get(code, "Unknown")
