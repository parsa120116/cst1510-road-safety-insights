"""Create, read, update and delete for users and collisions.

Every query uses ? placeholders. The values travel to SQLite separately from
the SQL text, so input such as  x' OR '1'='1  is stored as plain text and can
never change the meaning of the query (no SQL injection).
"""
import sqlite3
from typing import Optional

from src.database import DatabaseManager
from src.models import Collision, User

# Columns a user is allowed to sort or filter by. Column names cannot be
# placeholders in SQL, so they are checked against this allow-list instead.
SORTABLE_COLUMNS = {"collision_date", "severity", "speed_limit", "number_of_casualties", "id"}


class DuplicateError(Exception):
    """Raised when a UNIQUE value (username or collision reference) already exists."""


class UserRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    def add(self, username: str, password_hash: bytes, role: Optional[str] = "analyst") -> User:
        """Insert a user. role=None means 'admin if this is the first user, otherwise analyst'.

        That decision is made inside the single INSERT statement, so two people registering at the
        same moment cannot both see an empty table and both become admin (SQLite runs one write at a time).
        """
        role_sql = "CASE WHEN (SELECT COUNT(*) FROM users) = 0 THEN 'admin' ELSE 'analyst' END" \
            if role is None else "?"
        params = (username, password_hash) if role is None else (username, password_hash, role)
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(
                    f"INSERT INTO users (username, password_hash, role) VALUES (?, ?, {role_sql})", params,
                )
                new_id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            raise DuplicateError(f"Username '{username}' is already taken.") from exc
        return self.get_by_id(new_id)

    def get_by_username(self, username: str) -> Optional[User]:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        return self._to_user(row)

    def get_by_id(self, user_id: int) -> Optional[User]:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
        return self._to_user(row)

    def count(self) -> int:
        with self.db.connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM users").fetchone()[0]

    def update_password(self, user_id: int, new_hash: bytes) -> bool:
        with self.db.connect() as conn:
            cursor = conn.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
        return cursor.rowcount == 1

    @staticmethod
    def _to_user(row) -> Optional[User]:
        if row is None:
            return None
        return User(id=row["id"], username=row["username"], password_hash=bytes(row["password_hash"]),
                    role=row["role"], created_at=row["created_at"])


class CollisionRepository:
    def __init__(self, db: DatabaseManager):
        self.db = db

    # ---- Create -----------------------------------------------------------
    def add(self, collision: Collision, created_by: Optional[int] = None) -> Collision:
        problems = collision.validate()
        if problems:
            raise ValueError(" ".join(problems))
        record = collision.to_record()
        record["created_by"] = created_by
        columns = ", ".join(record)
        placeholders = ", ".join("?" for _ in record)   # one ? per value, never the value itself
        try:
            with self.db.connect() as conn:
                cursor = conn.execute(f"INSERT INTO collisions ({columns}) VALUES ({placeholders})",
                                      tuple(record.values()))
                collision.id = cursor.lastrowid
        except sqlite3.IntegrityError as exc:
            raise DuplicateError(f"Collision reference '{collision.collision_ref}' already exists.") from exc
        return collision

    def bulk_add(self, collisions: list[Collision]) -> int:
        """Insert many rows in one transaction (used once to seed from the CSV)."""
        records = [c.to_record() for c in collisions if c.is_valid()]
        if not records:
            return 0
        columns = ", ".join(records[0])
        placeholders = ", ".join("?" for _ in records[0])
        with self.db.connect() as conn:
            conn.executemany(f"INSERT OR IGNORE INTO collisions ({columns}) VALUES ({placeholders})",
                             [tuple(r.values()) for r in records])
        return len(records)

    # ---- Read -------------------------------------------------------------
    def get(self, collision_id: int) -> Optional[Collision]:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM collisions WHERE id = ?", (collision_id,)).fetchone()
        return Collision.from_row(row) if row else None

    def get_by_ref(self, collision_ref: str) -> Optional[Collision]:
        with self.db.connect() as conn:
            row = conn.execute("SELECT * FROM collisions WHERE collision_ref = ?", (collision_ref,)).fetchone()
        return Collision.from_row(row) if row else None

    def search(self, severity: Optional[int] = None, speed_limit: Optional[int] = None,
               ref_contains: str = "", order_by: str = "collision_date",
               descending: bool = True, limit: int = 200) -> list[Collision]:
        """Filtered list. Filters are added as extra '... AND col = ?' clauses with their own values."""
        if order_by not in SORTABLE_COLUMNS:
            raise ValueError(f"Cannot sort by '{order_by}'.")
        sql = "SELECT * FROM collisions WHERE 1 = 1"
        params: list = []
        if severity is not None:
            sql += " AND severity = ?"
            params.append(severity)
        if speed_limit is not None:
            sql += " AND speed_limit = ?"
            params.append(speed_limit)
        if ref_contains:
            sql += " AND collision_ref LIKE ?"
            params.append(f"%{ref_contains}%")
        sql += f" ORDER BY {order_by} {'DESC' if descending else 'ASC'} LIMIT ?"
        params.append(int(limit))
        with self.db.connect() as conn:
            rows = conn.execute(sql, params).fetchall()
        return [Collision.from_row(r) for r in rows]

    def all(self) -> list[Collision]:
        with self.db.connect() as conn:
            rows = conn.execute("SELECT * FROM collisions").fetchall()
        return [Collision.from_row(r) for r in rows]

    def count(self) -> int:
        with self.db.connect() as conn:
            return conn.execute("SELECT COUNT(*) FROM collisions").fetchone()[0]

    def created_by(self, collision_id: int) -> Optional[int]:
        """Id of the user who added the record (None for rows seeded from the CSV)."""
        with self.db.connect() as conn:
            row = conn.execute("SELECT created_by FROM collisions WHERE id = ?", (collision_id,)).fetchone()
        return row["created_by"] if row else None

    # ---- Update -----------------------------------------------------------
    def update(self, collision: Collision) -> bool:
        """Overwrite one existing row. WHERE id = ? makes sure only that row changes."""
        if collision.id is None:
            raise ValueError("Cannot update a collision that has no id.")
        problems = collision.validate()
        if problems:
            raise ValueError(" ".join(problems))
        record = collision.to_record()
        assignments = ", ".join(f"{column} = ?" for column in record)
        with self.db.connect() as conn:
            cursor = conn.execute(
                f"UPDATE collisions SET {assignments}, updated_at = datetime('now') WHERE id = ?",
                (*record.values(), collision.id),
            )
        return cursor.rowcount == 1

    # ---- Delete -----------------------------------------------------------
    def delete(self, collision_id: int) -> bool:
        """Delete one row. Without WHERE this would empty the whole table."""
        with self.db.connect() as conn:
            cursor = conn.execute("DELETE FROM collisions WHERE id = ?", (collision_id,))
        return cursor.rowcount == 1
