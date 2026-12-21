"""Runtime configuration for analysis thresholds."""
from __future__ import annotations

from dataclasses import asdict, dataclass
from typing import Any


@dataclass
class AnalyticsConfig:
    cloud_brightness_threshold: float = 0.55
    change_threshold: float = 0.1
    vegetation_ndvi_threshold: float = 0.35
    water_ndwi_threshold: float = 0.25
    max_cloud_cover_percent: float = 40.0
    histogram_bins: int = 10
    report_title: str = "Satellite Image Analytics Report"

    def __post_init__(self) -> None:
        for name in ("cloud_brightness_threshold", "change_threshold",
                     "vegetation_ndvi_threshold", "water_ndwi_threshold"):
            value = getattr(self, name)
            if not -1 <= value <= 1:
                raise ValueError(f"{name} must be within [-1, 1]")
        if not 0 <= self.max_cloud_cover_percent <= 100:
            raise ValueError("max_cloud_cover_percent must be within [0, 100]")
        if self.histogram_bins <= 0:
            raise ValueError("histogram_bins must be positive")

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "AnalyticsConfig":
        known = {f for f in cls.__dataclass_fields__}
        unknown = set(data) - known
        if unknown:
            raise ValueError(f"unknown config keys: {sorted(unknown)}")
        return cls(**data)
