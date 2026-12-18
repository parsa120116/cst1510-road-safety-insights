"""Shared test fixtures.

Each test gets a brand-new in-memory SQLite database, so tests never touch the
real data/road_safety.db and cannot affect each other.
"""
import sys
from datetime import date
from pathlib import Path

import pytest

# Make "import src..." work when pytest is run from the project root.
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from src.auth import AuthService                                    # noqa: E402
from src.database import DatabaseManager                            # noqa: E402
from src.models import Collision                                    # noqa: E402
from src.repositories import CollisionRepository, UserRepository    # noqa: E402

FAST_ROUNDS = 4   # minimum bcrypt cost: same algorithm, much faster tests


@pytest.fixture
def db():
    database = DatabaseManager(":memory:")
    database.create_schema()
    return database


@pytest.fixture
def users(db):
    return UserRepository(db)


@pytest.fixture
def collisions(db):
    return CollisionRepository(db)


@pytest.fixture
def auth(users):
    return AuthService(users, rounds=FAST_ROUNDS)


@pytest.fixture
def make_collision():
    """Factory: a valid collision, with any field overridable per test."""
    def _make(**overrides):
        values = dict(
            collision_ref="TEST-1", collision_date=date(2025, 3, 14), time="08:30", day_of_week=6,
            severity=2, number_of_vehicles=2, number_of_casualties=1, speed_limit=30, road_type=6,
            light_conditions=1, weather_conditions=1, road_surface_conditions=1, urban_or_rural=1,
            latitude=51.5, longitude=-0.1, police_force=1,
        )
        values.update(overrides)
        return Collision(**values)
    return _make


SAMPLE_CSV_HEADER = (
    "collision_index,date,time,day_of_week,collision_severity,number_of_vehicles,number_of_casualties,"
    "speed_limit,road_type,light_conditions,weather_conditions,road_surface_conditions,urban_or_rural_area,"
    "latitude,longitude,police_force\n"
)


@pytest.fixture
def csv_file(tmp_path):
    """Write a small CSV (header + given rows) to a temporary folder and return its path."""
    def _write(*rows, header=SAMPLE_CSV_HEADER):
        path = tmp_path / "collisions.csv"
        path.write_text(header + "".join(r + "\n" for r in rows), encoding="utf-8")
        return path
    return _write
