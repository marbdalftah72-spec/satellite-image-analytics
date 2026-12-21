"""Rule-based land-cover classification from spectral indices."""
from __future__ import annotations

from collections import Counter

from .models import Grid
from .utils import ensure_same_shape

LABELS = ("water", "vegetation", "built_up", "bare_soil", "snow_ice", "unknown")
LABEL_COLORS = {
    "water": "#2563eb", "vegetation": "#16a34a", "built_up": "#dc2626",
    "bare_soil": "#d97706", "snow_ice": "#e0f2fe", "unknown": "#9ca3af",
}


def classify_pixel(ndvi: float, ndwi: float, ndbi: float,
                   brightness: float | None = None) -> str:
    """Classify one pixel. Order matters: water and snow first."""
    if brightness is not None and brightness > 0.75 and ndvi < 0.1 and ndwi < 0.2:
        return "snow_ice"
    if ndwi > 0.25 and ndvi < 0.1:
        return "water"
    if ndvi >= 0.35:
        return "vegetation"
    if ndbi > 0.05 and ndvi < 0.3:
        return "built_up"
    if ndvi >= 0.12:
        return "vegetation"
    if ndvi >= -0.05:
        return "bare_soil"
    return "unknown"


def classify_grid(ndvi: Grid, ndwi: Grid, ndbi: Grid,
                  brightness: Grid | None = None) -> list[list[str]]:
    rows, cols = ensure_same_shape(ndvi, ndwi, ndbi)
    if brightness is not None:
        ensure_same_shape(ndvi, brightness)
    return [[classify_pixel(ndvi[r][c], ndwi[r][c], ndbi[r][c],
                             brightness[r][c] if brightness else None)
             for c in range(cols)] for r in range(rows)]


def class_fractions(labels: list[list[str]]) -> dict[str, float]:
    flat = [label for row in labels for label in row]
    if not flat:
        raise ValueError("labels must be non-empty")
    counts = Counter(flat)
    return {label: counts.get(label, 0) / len(flat) for label in LABELS}


def class_areas_km2(labels: list[list[str]], resolution_m: float) -> dict[str, float]:
    if resolution_m <= 0:
        raise ValueError("resolution_m must be positive")
    pixel_km2 = (resolution_m / 1000.0) ** 2
    counts = Counter(label for row in labels for label in row)
    return {label: counts.get(label, 0) * pixel_km2 for label in LABELS}


def dominant_class(labels: list[list[str]]) -> str:
    fractions = class_fractions(labels)
    return max(fractions, key=lambda k: fractions[k])


def classification_summary(labels: list[list[str]], resolution_m: float = 10.0) -> dict:
    return {
        "fractions": class_fractions(labels),
        "areas_km2": class_areas_km2(labels, resolution_m),
        "dominant": dominant_class(labels),
        "pixel_count": sum(len(row) for row in labels),
    }
