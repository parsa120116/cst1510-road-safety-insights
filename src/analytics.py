"""Turn a list of Collision objects into the numbers and tables the dashboard charts."""
from dataclasses import dataclass

import pandas as pd

from src import codes
from src.models import Collision


@dataclass
class Summary:
    total: int
    fatal: int
    serious: int
    casualties: int
    fatal_rate: float           # share of collisions that were fatal (0-1)
    killed_or_seriously_injured_rate: float


class CollisionAnalytics:
    """Wraps the collisions in a DataFrame once, then answers several questions about them."""

    def __init__(self, collisions: list[Collision]):
        self.frame = pd.DataFrame([{
            "id": c.id,
            "date": pd.Timestamp(c.collision_date),
            "hour": c.hour,
            "severity": c.severity,
            "severity_label": c.severity_label,
            "is_fatal": c.is_fatal,
            "casualties": c.number_of_casualties,
            "speed_limit": c.speed_limit,
            "light": codes.describe(c.light_conditions, codes.LIGHT_CONDITIONS),
            "weather": codes.describe(c.weather_conditions, codes.WEATHER_CONDITIONS),
            "surface": codes.describe(c.road_surface_conditions, codes.ROAD_SURFACE),
            "road_type": codes.describe(c.road_type, codes.ROAD_TYPE),
            "area": codes.describe(c.urban_or_rural, codes.URBAN_RURAL),
            "day": codes.describe(c.day_of_week, codes.DAY_OF_WEEK),
            "lat": c.latitude,
            "lon": c.longitude,
        } for c in collisions])

    @property
    def is_empty(self) -> bool:
        return self.frame.empty

    def filtered(self, speed_limits=None, areas=None) -> "CollisionAnalytics":
        """Return a new analytics object for a subset, so the original is never changed."""
        subset = CollisionAnalytics([])
        frame = self.frame
        if speed_limits:
            frame = frame[frame["speed_limit"].isin(speed_limits)]
        if areas:
            frame = frame[frame["area"].isin(areas)]
        subset.frame = frame
        return subset

    def summary(self) -> Summary:
        total = len(self.frame)
        if total == 0:
            return Summary(0, 0, 0, 0, 0.0, 0.0)
        fatal = int((self.frame["severity"] == 1).sum())
        serious = int((self.frame["severity"] == 2).sum())
        return Summary(
            total=total, fatal=fatal, serious=serious,
            casualties=int(self.frame["casualties"].sum()),
            fatal_rate=fatal / total,
            killed_or_seriously_injured_rate=(fatal + serious) / total,
        )

    def severity_counts(self) -> pd.DataFrame:
        order = list(codes.SEVERITY.values())
        counts = self.frame["severity_label"].value_counts().reindex(order, fill_value=0)
        return counts.rename_axis("severity").reset_index(name="collisions")

    def fatal_rate_by(self, column: str, min_collisions: int = 30) -> pd.DataFrame:
        """Fatal collisions as a % of all collisions in each group.

        Groups with fewer than min_collisions are left out: with tiny groups one
        fatal collision would look like a huge rate and mislead the reader.
        """
        grouped = self.frame.groupby(column).agg(collisions=("is_fatal", "size"), fatal=("is_fatal", "sum"))
        grouped = grouped[grouped["collisions"] >= min_collisions]
        grouped["fatal_rate_pct"] = (grouped["fatal"] / grouped["collisions"] * 100).round(2)
        return grouped.reset_index().sort_values("fatal_rate_pct", ascending=False)

    def by_hour(self) -> pd.DataFrame:
        hours = self.frame.dropna(subset=["hour"])
        counts = hours.groupby(["hour", "severity_label"]).size().reset_index(name="collisions")
        counts["hour"] = counts["hour"].astype(int)
        return counts

    def by_month(self) -> pd.DataFrame:
        monthly = self.frame.set_index("date").resample("MS").size()
        return monthly.rename_axis("month").reset_index(name="collisions")

    def map_points(self) -> pd.DataFrame:
        return self.frame.dropna(subset=["lat", "lon"])[["lat", "lon", "severity_label"]]
