"""Tests for registration, login and password hashing."""
from unittest.mock import patch

import bcrypt


def test_register_stores_a_bcrypt_hash_not_the_password(auth, users):
    result = auth.register("alice", "Secret123", "Secret123")
    assert result.ok
    stored = users.get_by_username("alice").password_hash
    assert stored != b"Secret123"
    assert stored.startswith(b"$2b$")                 # bcrypt format marker
    assert bcrypt.checkpw(b"Secret123", stored)


def test_same_password_gets_different_hashes_because_of_salt(auth):
    assert auth.hash_password("Secret123") != auth.hash_password("Secret123")


def test_login_succeeds_with_right_password_and_fails_with_wrong(auth):
    auth.register("bob", "Secret123", "Secret123")
    assert auth.login("bob", "Secret123").ok
    wrong = auth.login("bob", "secret123")             # case matters
    assert not wrong.ok


def test_unknown_user_and_wrong_password_give_the_same_message(auth):
    auth.register("carol", "Secret123", "Secret123")
    assert auth.login("nobody", "Secret123").message == auth.login("carol", "Wrong1234").message


def test_weak_password_and_mismatch_are_rejected(auth, users):
    assert not auth.register("dave", "short1A", "short1A").ok        # 7 characters
    assert not auth.register("dave", "alllowercase1", "alllowercase1").ok
    assert not auth.register("dave", "Secret123", "Secret124").ok
    assert users.get_by_username("dave") is None


def test_duplicate_username_is_rejected_case_insensitively(auth):
    assert auth.register("erin", "Secret123", "Secret123").ok
    second = auth.register("ERIN", "Secret123", "Secret123")
    assert not second.ok and "already taken" in second.message


def test_first_user_is_admin_and_later_users_are_analysts(auth):
    assert auth.register("first", "Secret123", "Secret123").user.role == "admin"
    assert auth.register("second", "Secret123", "Secret123").user.role == "analyst"


def test_login_uses_checkpw(auth):
    """Mocking: prove login delegates the comparison to bcrypt.checkpw."""
    auth.register("frank", "Secret123", "Secret123")
    with patch("src.auth.bcrypt.checkpw", return_value=False) as fake_checkpw:
        assert not auth.login("frank", "Secret123").ok
    fake_checkpw.assert_called_once()


def test_change_password(auth, users):
    user = auth.register("gina", "Secret123", "Secret123").user
    assert not auth.change_password(user, "WrongOld1", "NewPass123", "NewPass123").ok
    assert auth.change_password(user, "Secret123", "NewPass123", "NewPass123").ok
    assert auth.login("gina", "NewPass123").ok
    assert not auth.login("gina", "Secret123").ok


def test_overlong_password_at_login_is_refused_not_crashing(auth):
    """Regression (Codex review): bcrypt 5 raises ValueError above 72 bytes."""
    auth.register("hank", "Secret123", "Secret123")
    assert not auth.login("hank", "A1" * 50).ok


def test_role_is_decided_inside_the_insert(users):
    """Regression (Codex review): the first-admin rule lives in one SQL statement, so it cannot race."""
    assert users.add("u1", b"h", role=None).role == "admin"
    assert users.add("u2", b"h", role=None).role == "analyst"
