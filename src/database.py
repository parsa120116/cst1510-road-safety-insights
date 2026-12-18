"""SQLite connection and schema.

DatabaseManager owns the path to the database file and hands out connections.
Every connection uses sqlite3.Row so columns can be read by name, and turns on
foreign keys (SQLite leaves them off by default).
"""
import sqlite3
from contextlib import contextmanager
from pathlib import Path

SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    username      TEXT    NOT NULL UNIQUE COLLATE NOCASE,
    password_hash BLOB    NOT NULL,
    role          TEXT    NOT NULL DEFAULT 'analyst' CHECK (role IN ('analyst', 'admin')),
    created_at    TEXT    NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS collisions (
    id                      INTEGER PRIMARY KEY AUTOINCREMENT,
    collision_ref           TEXT    NOT NULL UNIQUE,
    collision_date          TEXT    NOT NULL,
    time                    TEXT,
    day_of_week             INTEGER NOT NULL,
    severity                INTEGER NOT NULL CHECK (severity IN (1, 2, 3)),
    number_of_vehicles      INTEGER NOT NULL CHECK (number_of_vehicles >= 1),
    number_of_casualties    INTEGER NOT NULL CHECK (number_of_casualties >= 1),
    speed_limit             INTEGER NOT NULL,
    road_type               INTEGER NOT NULL,
    light_conditions        INTEGER NOT NULL,
    weather_conditions      INTEGER NOT NULL,
    road_surface_conditions INTEGER NOT NULL,
    urban_or_rural          INTEGER NOT NULL,
    latitude                REAL,
    longitude               REAL,
    police_force            INTEGER,
    notes                   TEXT    DEFAULT '',
    created_by              INTEGER REFERENCES users(id) ON DELETE SET NULL,
    updated_at              TEXT
);

CREATE INDEX IF NOT EXISTS idx_collisions_severity ON collisions(severity);
CREATE INDEX IF NOT EXISTS idx_collisions_date     ON collisions(collision_date);
"""


class DatabaseManager:
    """Creates the schema and provides short-lived connections."""

    def __init__(self, db_path: Path | str):
        # ":memory:" is allowed for tests; every other value is a file path.
        self.db_path = str(db_path)
        if self.db_path != ":memory:":
            Path(self.db_path).parent.mkdir(parents=True, exist_ok=True)
        self._memory_connection = sqlite3.connect(":memory:") if self.db_path == ":memory:" else None
        if self._memory_connection is not None:
            self._configure(self._memory_connection)

    @staticmethod
    def _configure(connection: sqlite3.Connection) -> None:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")

    @contextmanager
    def connect(self):
        """Yield a connection; commit if the block succeeds, roll back if it raises.

        Using a context manager means no caller can forget to commit or close,
        and a failed write never leaves half-finished changes behind.
        """
        if self._memory_connection is not None:
            connection = self._memory_connection   # an in-memory DB disappears when closed
        else:
            connection = sqlite3.connect(self.db_path)
            self._configure(connection)
        try:
            yield connection
            connection.commit()
        except Exception:
            connection.rollback()
            raise
        finally:
            if self._memory_connection is None:
                connection.close()

    def create_schema(self) -> None:
        with self.connect() as connection:
            connection.executescript(SCHEMA)
