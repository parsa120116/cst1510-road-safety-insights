"""Domain classes: one Collision and one User.

Each row of the CSV and each row of the database becomes an object of one of
these classes, so the rest of the program works with named attributes
(collision.speed_limit) instead of positions in a tuple (row[21]).
"""
from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Optional

from src import codes


@dataclass
class Collision:
    """One police-reported road collision."""

    collision_ref: str
    collision_date: date
    time: str                      # "HH:MM", kept as text because SQLite has no time type
    day_of_week: int
    severity: int                  # 1 fatal, 2 serious, 3 slight
    number_of_vehicles: int
    number_of_casualties: int
    speed_limit: int
    road_type: int
    light_conditions: int
    weather_conditions: int
    road_surface_conditions: int
    urban_or_rural: int
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    police_force: int = codes.MISSING_CODE
    notes: str = ""
    id: Optional[int] = None       # set by the database after insert

    # ---- validation -----------------------------------------------------
    def validate(self) -> list[str]:
        """Return a list of problems; an empty list means the collision is valid.

        Used both when loading the CSV and when a user types in a new record,
        so the same rules protect the database whichever way data arrives.
        """
        problems = []
        if not self.collision_ref.strip():
            problems.append("Collision reference is required.")
        if self.severity not in codes.SEVERITY:
            problems.append("Severity must be 1 (fatal), 2 (serious) or 3 (slight).")
        if self.speed_limit not in codes.VALID_SPEED_LIMITS:
            problems.append(f"Speed limit must be one of {codes.VALID_SPEED_LIMITS}.")
        if self.number_of_vehicles < 1:
            problems.append("A collision involves at least one vehicle.")
        if self.number_of_casualties < 1:
            problems.append("Injury collisions have at least one casualty.")
        if self.time and self.hour is None:
            problems.append("Time must be in 24-hour HH:MM format.")
        if self.collision_date > date.today():
            problems.append("Collision date cannot be in the future.")
        return problems

    def is_valid(self) -> bool:
        return not self.validate()

    # ---- readable labels used by the dashboard --------------------------
    @property
    def severity_label(self) -> str:
        return codes.describe(self.severity, codes.SEVERITY)

    @property
    def is_fatal(self) -> bool:
        return self.severity == 1

    @property
    def is_dark(self) -> bool:
        """True for any of the four 'Darkness' light-condition codes."""
        return self.light_conditions in (4, 5, 6, 7)

    @property
    def hour(self) -> Optional[int]:
        """Hour of day (0-23) taken from the HH:MM time, or None if the time is malformed."""
        try:
            return datetime.strptime(self.time, "%H:%M").hour
        except (TypeError, ValueError):
            return None

    def to_record(self) -> dict:
        """Plain dict in the same order as the database columns (used for INSERT/UPDATE)."""
        return {
            "collision_ref": self.collision_ref,
            "collision_date": self.collision_date.isoformat(),
            "time": self.time,
            "day_of_week": self.day_of_week,
            "severity": self.severity,
            "number_of_vehicles": self.number_of_vehicles,
            "number_of_casualties": self.number_of_casualties,
            "speed_limit": self.speed_limit,
            "road_type": self.road_type,
            "light_conditions": self.light_conditions,
            "weather_conditions": self.weather_conditions,
            "road_surface_conditions": self.road_surface_conditions,
            "urban_or_rural": self.urban_or_rural,
            "latitude": self.latitude,
            "longitude": self.longitude,
            "police_force": self.police_force,
            "notes": self.notes,
        }

    @classmethod
    def from_row(cls, row) -> "Collision":
        """Build a Collision from a sqlite3.Row (the reverse of to_record)."""
        return cls(
            id=row["id"],
            collision_ref=row["collision_ref"],
            collision_date=date.fromisoformat(row["collision_date"]),
            time=row["time"],
            day_of_week=row["day_of_week"],
            severity=row["severity"],
            number_of_vehicles=row["number_of_vehicles"],
            number_of_casualties=row["number_of_casualties"],
            speed_limit=row["speed_limit"],
            road_type=row["road_type"],
            light_conditions=row["light_conditions"],
            weather_conditions=row["weather_conditions"],
            road_surface_conditions=row["road_surface_conditions"],
            urban_or_rural=row["urban_or_rural"],
            latitude=row["latitude"],
            longitude=row["longitude"],
            police_force=row["police_force"],
            notes=row["notes"] or "",
        )


@dataclass
class User:
    """A registered dashboard user. Only the bcrypt hash is ever stored, never the password."""

    username: str
    password_hash: bytes = field(repr=False)   # repr=False keeps the hash out of logs and print()
    role: str = "analyst"
    created_at: Optional[str] = None
    id: Optional[int] = None

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"
