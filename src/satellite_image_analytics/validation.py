"""Input validation returning structured issue lists."""
from __future__ import annotations

from typing import Any

from .models import KNOWN_BANDS, Scene
from .utils import parse_date


def validate_grid(grid: Any, name: str = "grid") -> list[str]:
    issues: list[str] = []
    if not isinstance(grid, list) or not grid:
        return [f"{name}: must be a non-empty list of rows"]
    width = None
    for r, row in enumerate(grid):
        if not isinstance(row, list) or not row:
            issues.append(f"{name}: row {r} must be a non-empty list")
            continue
        if width is None:
            width = len(row)
        elif len(row) != width:
            issues.append(f"{name}: row {r} length {len(row)} != {width}")
        for c, value in enumerate(row):
            if not isinstance(value, (int, float)) or isinstance(value, bool):
                issues.append(f"{name}: [{r}][{c}] is not numeric")
    return issues


def validate_scene_dict(data: Any) -> list[str]:
    """Validate a raw scene mapping; empty list means valid."""
    if not isinstance(data, dict):
        return ["scene must be a mapping"]
    issues: list[str] = []
    for key in ("scene_id", "sensor", "acquired", "bbox", "bands"):
        if key not in data:
            issues.append(f"missing required field: {key}")
    if issues:
        return issues
    try:
        parse_date(str(data["acquired"]))
    except ValueError:
        issues.append("acquired must be an ISO date (YYYY-MM-DD)")
    bbox = data["bbox"]
    if not isinstance(bbox, dict) or not {"min_lon", "min_lat", "max_lon", "max_lat"} <= bbox.keys():
        issues.append("bbox must contain min_lon/min_lat/max_lon/max_lat")
    bands = data["bands"]
    if not isinstance(bands, dict) or not bands:
        issues.append("bands must be a non-empty mapping")
    else:
        for name, grid in bands.items():
            if name not in KNOWN_BANDS:
                issues.append(f"unknown band: {name}")
            issues.extend(validate_grid(grid, name=f"band {name}"))
    cloud = data.get("cloud_cover", 0)
    if not isinstance(cloud, (int, float)) or not 0 <= cloud <= 100:
        issues.append("cloud_cover must be within [0, 100]")
    if not issues:
        try:
            Scene.from_dict(data)
        except (ValueError, KeyError, TypeError) as exc:
            issues.append(str(exc))
    return issues


def require_valid_scene_dict(data: Any) -> Scene:
    issues = validate_scene_dict(data)
    if issues:
        raise ValueError("invalid scene: " + "; ".join(issues))
    return Scene.from_dict(data)
