"""Core domain models: bounding boxes and multispectral scenes."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from .utils import ensure_same_shape, parse_date

Grid = list[list[float]]
KNOWN_BANDS = ("blue", "green", "red", "red_edge", "nir", "swir1", "swir2", "thermal")


@dataclass(frozen=True)
class BoundingBox:
    """Geographic bounding box in decimal degrees (WGS84)."""

    min_lon: float
    min_lat: float
    max_lon: float
    max_lat: float

    def __post_init__(self) -> None:
        if not (-180 <= self.min_lon <= 180 and -180 <= self.max_lon <= 180):
            raise ValueError("longitude must be within [-180, 180]")
        if not (-90 <= self.min_lat <= 90 and -90 <= self.max_lat <= 90):
            raise ValueError("latitude must be within [-90, 90]")
        if self.min_lon >= self.max_lon:
            raise ValueError("min_lon must be < max_lon")
        if self.min_lat >= self.max_lat:
            raise ValueError("min_lat must be < max_lat")

    @property
    def width_deg(self) -> float:
        return self.max_lon - self.min_lon

    @property
    def height_deg(self) -> float:
        return self.max_lat - self.min_lat

    @property
    def center(self) -> tuple[float, float]:
        return ((self.min_lon + self.max_lon) / 2, (self.min_lat + self.max_lat) / 2)

    def contains(self, lon: float, lat: float) -> bool:
        return self.min_lon <= lon <= self.max_lon and self.min_lat <= lat <= self.max_lat

    def intersects(self, other: "BoundingBox") -> bool:
        return not (
            self.max_lon < other.min_lon or other.max_lon < self.min_lon
            or self.max_lat < other.min_lat or other.max_lat < self.min_lat
        )

    def intersection(self, other: "BoundingBox") -> "BoundingBox | None":
        if not self.intersects(other):
            return None
        return BoundingBox(
            max(self.min_lon, other.min_lon), max(self.min_lat, other.min_lat),
            min(self.max_lon, other.max_lon), min(self.max_lat, other.max_lat),
        )

    def to_dict(self) -> dict[str, float]:
        return {"min_lon": self.min_lon, "min_lat": self.min_lat,
                "max_lon": self.max_lon, "max_lat": self.max_lat}

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "BoundingBox":
        return cls(float(data["min_lon"]), float(data["min_lat"]),
                   float(data["max_lon"]), float(data["max_lat"]))


@dataclass
class Scene:
    """One multispectral acquisition: named band grids plus metadata."""

    scene_id: str
    sensor: str
    acquired: str  # ISO date YYYY-MM-DD
    bbox: BoundingBox
    bands: dict[str, Grid]
    cloud_cover: float = 0.0  # percent 0..100
    resolution_m: float = 10.0
    metadata: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.scene_id.strip():
            raise ValueError("scene_id must be non-empty")
        if not self.sensor.strip():
            raise ValueError("sensor must be non-empty")
        parse_date(self.acquired)
        if not self.bands:
            raise ValueError("scene must contain at least one band")
        unknown = set(self.bands) - set(KNOWN_BANDS)
        if unknown:
            raise ValueError(f"unknown bands: {sorted(unknown)}")
        ensure_same_shape(*self.bands.values())
        if not 0 <= self.cloud_cover <= 100:
            raise ValueError("cloud_cover must be within [0, 100]")
        if self.resolution_m <= 0:
            raise ValueError("resolution_m must be positive")
        for name, grid in self.bands.items():
            for row in grid:
                for value in row:
                    if not -0.5 <= float(value) <= 1.5:
                        raise ValueError(f"band {name} value {value} outside reflectance tolerance")

    @property
    def shape(self) -> tuple[int, int]:
        grid = next(iter(self.bands.values()))
        return (len(grid), len(grid[0]))

    @property
    def pixel_count(self) -> int:
        rows, cols = self.shape
        return rows * cols

    @property
    def area_km2(self) -> float:
        return self.pixel_count * (self.resolution_m / 1000.0) ** 2

    def band(self, name: str) -> Grid:
        try:
            return self.bands[name]
        except KeyError as exc:
            raise KeyError(f"scene {self.scene_id} has no band {name!r}") from exc

    def has_bands(self, *names: str) -> bool:
        return all(name in self.bands for name in names)

    def summary(self) -> dict[str, Any]:
        return {
            "scene_id": self.scene_id, "sensor": self.sensor,
            "acquired": self.acquired, "bbox": self.bbox.to_dict(),
            "bands": sorted(self.bands), "shape": list(self.shape),
            "cloud_cover": self.cloud_cover, "resolution_m": self.resolution_m,
            "area_km2": round(self.area_km2, 6),
        }

    def to_dict(self) -> dict[str, Any]:
        data = self.summary()
        data["bands"] = self.bands
        data["metadata"] = self.metadata
        return data

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Scene":
        return cls(
            scene_id=str(data["scene_id"]), sensor=str(data["sensor"]),
            acquired=str(data["acquired"]),
            bbox=BoundingBox.from_dict(data["bbox"]),
            bands={k: [[float(v) for v in row] for row in grid]
                   for k, grid in data["bands"].items()},
            cloud_cover=float(data.get("cloud_cover", 0.0)),
            resolution_m=float(data.get("resolution_m", 10.0)),
            metadata=dict(data.get("metadata", {})),
        )


def make_sample_scene(scene_id: str = "SAMPLE-001", sensor: str = "Sentinel-2",
                      acquired: str = "2026-06-15", size: int = 8,
                      vegetation_shift: float = 0.0) -> Scene:
    """Deterministic synthetic scene: vegetation west, water east, town centre.

    ``vegetation_shift`` raises NIR / lowers red to simulate greening between
    acquisitions, which makes change-detection demos meaningful.
    """
    if size < 2:
        raise ValueError("size must be >= 2")
    bands: dict[str, Grid] = {name: [] for name in
                              ("blue", "green", "red", "nir", "swir1")}
    for r in range(size):
        rows: dict[str, list[float]] = {name: [] for name in bands}
        for c in range(size):
            frac = c / (size - 1)
            centre = abs(r - size / 2) < size / 4 and abs(c - size / 2) < size / 4
            if frac > 0.8:  # water
                vals = dict(blue=0.10, green=0.08, red=0.04, nir=0.02, swir1=0.01)
            elif centre:  # built-up
                vals = dict(blue=0.16, green=0.17, red=0.20, nir=0.22, swir1=0.28)
            else:  # vegetation, greener to the west
                green_boost = (1 - frac) * 0.15
                vals = dict(blue=0.04, green=0.09 + green_boost / 3,
                            red=max(0.02, 0.07 - vegetation_shift),
                            nir=0.38 + green_boost + vegetation_shift,
                            swir1=0.14)
            # A bright cloud patch in the north-west corner.
            if r < 2 and c < 2:
                vals = dict(blue=0.85, green=0.86, red=0.85, nir=0.84, swir1=0.60)
            for name, value in vals.items():
                rows[name].append(round(min(value, 1.0), 4))
        for name in bands:
            bands[name].append(rows[name])
    return Scene(scene_id=scene_id, sensor=sensor, acquired=acquired,
                 bbox=BoundingBox(31.0, 30.0, 31.1, 30.1), bands=bands,
                 cloud_cover=6.25, resolution_m=10.0,
                 metadata={"source": "synthetic-sample"})
