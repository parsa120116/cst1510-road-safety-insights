"""Settings read from the environment (.env locally, secrets on Streamlit Cloud).

Nothing secret is hard-coded here: values come from environment variables with
safe defaults, so the app runs straight after `git clone` without any .env.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# load_dotenv does nothing if .env does not exist, and never overrides variables
# that are already set (for example by Streamlit Cloud).
load_dotenv(PROJECT_ROOT / ".env")


def _path_setting(name: str, default: str) -> Path:
    """Return an absolute path from an environment variable, relative to the project root."""
    path = Path(os.getenv(name, default))
    return path if path.is_absolute() else PROJECT_ROOT / path


DB_PATH = _path_setting("DB_PATH", "data/road_safety.db")
DATA_PATH = _path_setting("DATA_PATH", "data/dft_collisions_2025_sample.csv")
BCRYPT_ROUNDS = int(os.getenv("BCRYPT_ROUNDS", "12"))
