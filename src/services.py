"""Wire everything together: database, repositories, auth and first-run seeding.

Kept free of Streamlit so the tests can build the same objects the app uses.
"""
from dataclasses import dataclass
from pathlib import Path

from src.auth import AuthService
from src.data_loader import CollisionDataLoader, LoadReport
from src.database import DatabaseManager
from src.repositories import CollisionRepository, UserRepository


@dataclass
class AppServices:
    db: DatabaseManager
    users: UserRepository
    collisions: CollisionRepository
    auth: AuthService
    load_report: LoadReport


def build_services(db_path, data_path: Path, bcrypt_rounds: int = 12) -> AppServices:
    db = DatabaseManager(db_path)
    db.create_schema()
    users = UserRepository(db)
    collisions = CollisionRepository(db)

    loader = CollisionDataLoader(data_path)
    # Seed only once: if the table already has rows, user edits are kept and the CSV is not re-read.
    if collisions.count() == 0:
        collisions.bulk_add(loader.load_collisions())
    return AppServices(db, users, collisions, AuthService(users, bcrypt_rounds), loader.report)
