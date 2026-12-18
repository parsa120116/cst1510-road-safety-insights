"""Tests for the numbers shown on the dashboard, and for first-run seeding."""
import pytest

from src import config
from src.analytics import CollisionAnalytics
from src.services import build_services


def test_summary_counts_and_rates(make_collision):
    data = [make_collision(collision_ref=str(i), severity=s, number_of_casualties=2)
            for i, s in enumerate([1, 2, 3, 3])]
    summary = CollisionAnalytics(data).summary()
    assert summary.total == 4 and summary.fatal == 1 and summary.serious == 1
    assert summary.casualties == 8
    assert summary.fatal_rate == pytest.approx(0.25)
    assert summary.killed_or_seriously_injured_rate == pytest.approx(0.5)


def test_empty_data_does_not_divide_by_zero():
    assert CollisionAnalytics([]).summary().fatal_rate == 0.0


def test_fatal_rate_by_speed_skips_tiny_groups(make_collision):
    data = [make_collision(collision_ref=f"a{i}", speed_limit=60, severity=1 if i < 3 else 3) for i in range(30)]
    data.append(make_collision(collision_ref="tiny", speed_limit=20, severity=1))   # 1 collision only
    table = CollisionAnalytics(data).fatal_rate_by("speed_limit")
    assert list(table["speed_limit"]) == [60]
    assert table.iloc[0]["fatal_rate_pct"] == 10.0


def test_build_services_seeds_once(tmp_path):
    """First run loads the CSV; a second run must not insert the rows again."""
    db_file = tmp_path / "app.db"
    first = build_services(db_file, config.DATA_PATH, bcrypt_rounds=4)
    assert first.collisions.count() == 8000
    second = build_services(db_file, config.DATA_PATH, bcrypt_rounds=4)
    assert second.collisions.count() == 8000
