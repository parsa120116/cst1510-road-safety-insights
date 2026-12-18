"""Load the DfT CSV, clean it with pandas and turn every good row into a Collision object."""
from dataclasses import dataclass, field
from pathlib import Path

import pandas as pd

from src import codes
from src.models import Collision

# Only the columns the app uses; the other 30 DfT columns are ignored on purpose.
REQUIRED_COLUMNS = [
    "collision_index", "date", "time", "day_of_week", "collision_severity",
    "number_of_vehicles", "number_of_casualties", "speed_limit", "road_type",
    "light_conditions", "weather_conditions", "road_surface_conditions",
    "urban_or_rural_area", "latitude", "longitude", "police_force",
]

INTEGER_COLUMNS = [
    "day_of_week", "collision_severity", "number_of_vehicles", "number_of_casualties",
    "speed_limit", "road_type", "light_conditions", "weather_conditions",
    "road_surface_conditions", "urban_or_rural_area", "police_force",
]


class DataLoadError(Exception):
    """Raised when the file is missing or does not look like DfT collision data."""


@dataclass
class LoadReport:
    """What happened during loading, shown on the dashboard so data quality is visible."""

    rows_read: int = 0
    rows_kept: int = 0
    rows_dropped: int = 0
    reasons: dict = field(default_factory=dict)


class CollisionDataLoader:
    """Reads one CSV file and produces clean Collision objects.

    A class (rather than a loose function) keeps the file path, the cleaned
    DataFrame and the LoadReport together, so the dashboard can ask the same
    loader both for the objects and for a summary of what was cleaned.
    """

    def __init__(self, csv_path: Path):
        self.csv_path = Path(csv_path)
        self.report = LoadReport()
        self.frame: pd.DataFrame | None = None

    def load_frame(self) -> pd.DataFrame:
        """Read the CSV and return a cleaned DataFrame."""
        if not self.csv_path.exists():
            raise DataLoadError(f"Data file not found: {self.csv_path}")
        try:
            # dtype=str: read everything as text first, then convert deliberately below,
            # so one bad value cannot silently turn a whole column into floats.
            raw = pd.read_csv(self.csv_path, dtype=str)
        except (pd.errors.EmptyDataError, pd.errors.ParserError) as exc:
            raise DataLoadError(f"Could not parse {self.csv_path.name}: {exc}") from exc

        missing = [c for c in REQUIRED_COLUMNS if c not in raw.columns]
        if missing:
            raise DataLoadError(f"Missing columns: {', '.join(missing)}")

        self.report = LoadReport(rows_read=len(raw))
        self.frame = self._clean(raw[REQUIRED_COLUMNS].copy())
        self.report.rows_kept = len(self.frame)
        self.report.rows_dropped = self.report.rows_read - self.report.rows_kept
        return self.frame

    def _drop(self, frame: pd.DataFrame, bad_mask: pd.Series, reason: str) -> pd.DataFrame:
        """Remove rows matching bad_mask and remember how many were removed and why."""
        count = int(bad_mask.sum())
        if count:
            self.report.reasons[reason] = self.report.reasons.get(reason, 0) + count
        return frame[~bad_mask]

    def _clean(self, frame: pd.DataFrame) -> pd.DataFrame:
        # 1. Strip stray spaces so " 30" and "30" are treated the same.
        frame = frame.apply(lambda col: col.str.strip())

        # 2. Numeric columns: anything that is not a number becomes NaN, then the row is dropped.
        for column in INTEGER_COLUMNS:
            frame[column] = pd.to_numeric(frame[column], errors="coerce")
        frame = self._drop(frame, frame[INTEGER_COLUMNS].isna().any(axis=1), "non-numeric code")
        # Codes are whole numbers: 1.9 must be rejected, not silently truncated to 1 by astype(int).
        frame = self._drop(frame, (frame[INTEGER_COLUMNS] % 1 != 0).any(axis=1), "non-integer code")
        frame[INTEGER_COLUMNS] = frame[INTEGER_COLUMNS].astype(int)

        # A row without a reference cannot be stored or identified later.
        frame = self._drop(frame, frame["collision_index"].fillna("").eq(""), "missing reference")

        # 3. Dates are day-first in the DfT file (04/02/2025 is 4 February).
        frame["date"] = pd.to_datetime(frame["date"], format="%d/%m/%Y", errors="coerce")
        frame = self._drop(frame, frame["date"].isna(), "bad date")

        # 4. The target variable must be a real severity, otherwise the row is useless.
        frame = self._drop(frame, ~frame["collision_severity"].isin(codes.SEVERITY), "unknown severity")
        frame = self._drop(frame, ~frame["speed_limit"].isin(codes.VALID_SPEED_LIMITS), "invalid speed limit")

        # 5. Coordinates are optional: keep the row, just leave them empty (NaN -> None later).
        frame["latitude"] = pd.to_numeric(frame["latitude"], errors="coerce")
        frame["longitude"] = pd.to_numeric(frame["longitude"], errors="coerce")

        # 6. Duplicate references would break the UNIQUE constraint in the database.
        frame = self._drop(frame, frame["collision_index"].duplicated(), "duplicate reference")

        frame["time"] = frame["time"].fillna("")
        return frame.reset_index(drop=True)

    def load_collisions(self) -> list[Collision]:
        """Return one Collision object per clean row."""
        frame = self.frame if self.frame is not None else self.load_frame()
        collisions = []
        for row in frame.itertuples(index=False):
            collisions.append(Collision(
                collision_ref=row.collision_index,
                collision_date=row.date.date(),
                time=row.time,
                day_of_week=row.day_of_week,
                severity=row.collision_severity,
                number_of_vehicles=row.number_of_vehicles,
                number_of_casualties=row.number_of_casualties,
                speed_limit=row.speed_limit,
                road_type=row.road_type,
                light_conditions=row.light_conditions,
                weather_conditions=row.weather_conditions,
                road_surface_conditions=row.road_surface_conditions,
                urban_or_rural=row.urban_or_rural_area,
                latitude=None if pd.isna(row.latitude) else float(row.latitude),
                longitude=None if pd.isna(row.longitude) else float(row.longitude),
                police_force=row.police_force,
            ))
        return collisions
