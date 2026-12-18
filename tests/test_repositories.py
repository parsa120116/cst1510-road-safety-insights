"""Tests for SQLite CRUD on collisions."""
import pytest

from src.repositories import DuplicateError


def test_create_and_read_back(collisions, make_collision):
    saved = collisions.add(make_collision(notes="near school"))
    assert saved.id is not None
    loaded = collisions.get(saved.id)
    assert loaded == saved                          # dataclass equality compares every field


def test_update_changes_only_the_target_row(collisions, make_collision):
    first = collisions.add(make_collision(collision_ref="R1"))
    second = collisions.add(make_collision(collision_ref="R2"))
    first.severity = 1
    first.notes = "upgraded to fatal"
    assert collisions.update(first)
    assert collisions.get(first.id).severity == 1
    assert collisions.get(second.id).severity == 2   # untouched: WHERE id = ? worked


def test_delete_removes_one_row(collisions, make_collision):
    keep = collisions.add(make_collision(collision_ref="K"))
    gone = collisions.add(make_collision(collision_ref="G"))
    assert collisions.delete(gone.id)
    assert collisions.get(gone.id) is None
    assert collisions.get(keep.id) is not None
    assert not collisions.delete(gone.id)            # deleting twice reports nothing deleted


def test_invalid_collision_is_not_saved(collisions, make_collision):
    with pytest.raises(ValueError, match="Speed limit"):
        collisions.add(make_collision(speed_limit=35))
    with pytest.raises(ValueError, match="HH:MM"):
        collisions.add(make_collision(time="25:99"))
    assert collisions.count() == 0


def test_duplicate_reference_is_rejected(collisions, make_collision):
    collisions.add(make_collision(collision_ref="DUP"))
    with pytest.raises(DuplicateError):
        collisions.add(make_collision(collision_ref="DUP"))


def test_sql_injection_text_is_treated_as_data(collisions, make_collision):
    """A classic injection string must match nothing and must not drop or reveal rows."""
    collisions.add(make_collision(collision_ref="SAFE-1"))
    attack = "' OR '1'='1"
    assert collisions.search(ref_contains=attack) == []
    assert collisions.get_by_ref(attack) is None
    malicious = collisions.add(make_collision(collision_ref="X'); DROP TABLE collisions;--"))
    assert collisions.get(malicious.id).collision_ref == "X'); DROP TABLE collisions;--"
    assert collisions.count() == 2                   # table still exists with both rows


def test_search_filters_and_rejects_unknown_sort_column(collisions, make_collision):
    collisions.add(make_collision(collision_ref="F1", severity=1, speed_limit=60))
    collisions.add(make_collision(collision_ref="S1", severity=3, speed_limit=30))
    assert [c.collision_ref for c in collisions.search(severity=1)] == ["F1"]
    assert [c.collision_ref for c in collisions.search(speed_limit=30)] == ["S1"]
    with pytest.raises(ValueError):
        collisions.search(order_by="severity; DROP TABLE users")


def test_created_by_records_the_owner(collisions, users, make_collision, auth):
    owner = auth.register("owner", "Secret123", "Secret123").user
    row = collisions.add(make_collision(), created_by=owner.id)
    assert collisions.created_by(row.id) == owner.id
