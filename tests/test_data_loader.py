"""Tests for loading and cleaning the DfT CSV."""
import pytest

from src import config
from src.data_loader import CollisionDataLoader, DataLoadError

GOOD = "A1,04/02/2025,15:00,3,3,1,1,30,6,1,1,1,1,54.56,-1.26,17"


def test_clean_rows_become_collision_objects(csv_file):
    collisions = CollisionDataLoader(csv_file(GOOD)).load_collisions()
    assert len(collisions) == 1
    first = collisions[0]
    assert first.collision_ref == "A1"
    assert first.collision_date.month == 2          # 04/02/2025 is read day-first: 4 February
    assert first.speed_limit == 30 and first.severity == 3


def test_bad_rows_are_dropped_and_reported(csv_file):
    loader = CollisionDataLoader(csv_file(
        GOOD,
        "A2,31/02/2025,10:00,3,3,1,1,30,6,1,1,1,1,54.5,-1.2,17",   # impossible date
        "A3,05/02/2025,10:00,3,9,1,1,30,6,1,1,1,1,54.5,-1.2,17",   # severity 9 does not exist
        "A4,05/02/2025,10:00,3,3,1,1,abc,6,1,1,1,1,54.5,-1.2,17",  # speed limit not a number
        "A1,06/02/2025,10:00,3,3,1,1,30,6,1,1,1,1,54.5,-1.2,17",   # duplicate reference
    ))
    collisions = loader.load_collisions()
    assert [c.collision_ref for c in collisions] == ["A1"]
    assert loader.report.rows_read == 5 and loader.report.rows_dropped == 4
    assert loader.report.reasons == {"bad date": 1, "unknown severity": 1,
                                     "non-numeric code": 1, "duplicate reference": 1}


def test_missing_coordinates_keep_the_row(csv_file):
    collisions = CollisionDataLoader(csv_file("A5,05/02/2025,10:00,3,1,1,1,60,6,1,1,1,2,,,17")).load_collisions()
    assert len(collisions) == 1
    assert collisions[0].latitude is None and collisions[0].longitude is None


def test_missing_file_raises_clear_error(tmp_path):
    with pytest.raises(DataLoadError, match="not found"):
        CollisionDataLoader(tmp_path / "nope.csv").load_frame()


def test_wrong_columns_raise_clear_error(csv_file):
    with pytest.raises(DataLoadError, match="Missing columns"):
        CollisionDataLoader(csv_file("1,2", header="a,b\n")).load_frame()


def test_shipped_sample_loads_without_losing_rows():
    """The real data file in the repo must load completely (guards against format changes)."""
    loader = CollisionDataLoader(config.DATA_PATH)
    collisions = loader.load_collisions()
    assert len(collisions) == 8000
    assert {c.severity for c in collisions} == {1, 2, 3}


def test_decimal_codes_and_missing_reference_are_rejected(csv_file):
    """Regression (Codex review): 1.9 must not be truncated to 1, and an empty reference must not crash."""
    loader = CollisionDataLoader(csv_file(
        GOOD,
        "A6,05/02/2025,10:00,3,1.9,1,1,30,6,1,1,1,1,54.5,-1.2,17",
        ",05/02/2025,10:00,3,3,1,1,30,6,1,1,1,1,54.5,-1.2,17",
    ))
    assert [c.collision_ref for c in loader.load_collisions()] == ["A1"]
    assert loader.report.reasons == {"non-integer code": 1, "missing reference": 1}
