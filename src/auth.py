"""Registration and login with bcrypt.

bcrypt is a one-way, deliberately slow hash. gensalt() creates a random salt
for every password, and the salt is stored inside the hash string itself
($2b$12$<22-char salt><31-char hash>). checkpw() reads that salt back out,
hashes the typed password with it and compares the results, so the original
password never has to be stored or decrypted.
"""
import re
from dataclasses import dataclass
from typing import Optional

import bcrypt

from src.models import User
from src.repositories import DuplicateError, UserRepository

USERNAME_PATTERN = re.compile(r"^[A-Za-z0-9_.-]{3,30}$")
MIN_PASSWORD_LENGTH = 8
MAX_PASSWORD_BYTES = 72          # bcrypt ignores anything after 72 bytes, so longer passwords are refused


@dataclass
class AuthResult:
    ok: bool
    message: str
    user: Optional[User] = None


class AuthService:
    """All authentication rules in one place; the Streamlit pages only call these methods."""

    def __init__(self, users: UserRepository, rounds: int = 12):
        self.users = users
        self.rounds = rounds

    # ---- hashing ----------------------------------------------------------
    def hash_password(self, password: str) -> bytes:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=self.rounds))

    @staticmethod
    def verify_password(password: str, password_hash: bytes) -> bool:
        encoded = password.encode("utf-8")
        # bcrypt 5 raises ValueError for inputs over 72 bytes; no stored password can be that long,
        # so such input is simply wrong (and must not crash the login page).
        if len(encoded) > MAX_PASSWORD_BYTES:
            return False
        return bcrypt.checkpw(encoded, password_hash)

    # ---- validation -------------------------------------------------------
    @staticmethod
    def password_problems(password: str) -> list[str]:
        problems = []
        if len(password) < MIN_PASSWORD_LENGTH:
            problems.append(f"at least {MIN_PASSWORD_LENGTH} characters")
        if len(password.encode("utf-8")) > MAX_PASSWORD_BYTES:
            problems.append(f"at most {MAX_PASSWORD_BYTES} bytes")
        if not re.search(r"[A-Z]", password):
            problems.append("an upper-case letter")
        if not re.search(r"[a-z]", password):
            problems.append("a lower-case letter")
        if not re.search(r"\d", password):
            problems.append("a digit")
        return problems

    # ---- use cases --------------------------------------------------------
    def register(self, username: str, password: str, confirm: str) -> AuthResult:
        username = username.strip()
        if not USERNAME_PATTERN.match(username):
            return AuthResult(False, "Username must be 3-30 letters, digits, dots, dashes or underscores.")
        if password != confirm:
            return AuthResult(False, "Passwords do not match.")
        problems = self.password_problems(password)
        if problems:
            return AuthResult(False, "Password needs " + ", ".join(problems) + ".")
        try:
            # role=None: the repository makes the very first account admin, inside the INSERT itself.
            user = self.users.add(username, self.hash_password(password), role=None)
        except DuplicateError as exc:
            return AuthResult(False, str(exc))
        return AuthResult(True, f"Account '{user.username}' created. You can now log in.", user)

    def login(self, username: str, password: str) -> AuthResult:
        user = self.users.get_by_username(username.strip())
        # Same message for "no such user" and "wrong password", so an attacker
        # cannot use the login form to find out which usernames exist.
        if user is None or not self.verify_password(password, user.password_hash):
            return AuthResult(False, "Invalid username or password.")
        return AuthResult(True, f"Welcome back, {user.username}.", user)

    def change_password(self, user: User, current: str, new: str, confirm: str) -> AuthResult:
        if not self.verify_password(current, user.password_hash):
            return AuthResult(False, "Current password is wrong.")
        if new != confirm:
            return AuthResult(False, "New passwords do not match.")
        problems = self.password_problems(new)
        if problems:
            return AuthResult(False, "Password needs " + ", ".join(problems) + ".")
        new_hash = self.hash_password(new)
        self.users.update_password(user.id, new_hash)
        user.password_hash = new_hash
        return AuthResult(True, "Password changed.", user)
