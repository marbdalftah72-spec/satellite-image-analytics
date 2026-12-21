"""Geodesy and Web-Mercator tile helpers."""
from __future__ import annotations

import math

from .models import BoundingBox

EARTH_RADIUS_KM = 6371.0088


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    for lat in (lat1, lat2):
        if not -90 <= lat <= 90:
            raise ValueError("latitude out of range")
    for lon in (lon1, lon2):
        if not -180 <= lon <= 180:
            raise ValueError("longitude out of range")
    phi1, phi2 = math.radians(lat1), math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(min(1.0, math.sqrt(a)))


def bbox_area_km2(bbox: BoundingBox) -> float:
    """Approximate area using mean-latitude longitude scaling."""
    lat_km = bbox.height_deg * 111.32
    lon_km = bbox.width_deg * 111.32 * math.cos(math.radians(bbox.center[1]))
    return abs(lat_km * lon_km)


def bbox_diagonal_km(bbox: BoundingBox) -> float:
    return haversine_km(bbox.min_lat, bbox.min_lon, bbox.max_lat, bbox.max_lon)


def expand_bbox(bbox: BoundingBox, margin_deg: float) -> BoundingBox:
    if margin_deg < 0:
        raise ValueError("margin must be non-negative")
    return BoundingBox(
        max(-180.0, bbox.min_lon - margin_deg), max(-90.0, bbox.min_lat - margin_deg),
        min(180.0, bbox.max_lon + margin_deg), min(90.0, bbox.max_lat + margin_deg),
    )


def tile_for_latlon(lat: float, lon: float, zoom: int) -> tuple[int, int, int]:
    """Slippy-map tile (x, y, zoom) containing a coordinate."""
    if not 0 <= zoom <= 22:
        raise ValueError("zoom must be within [0, 22]")
    if not -85.0511 <= lat <= 85.0511:
        raise ValueError("latitude outside Web-Mercator range")
    if not -180 <= lon <= 180:
        raise ValueError("longitude out of range")
    n = 2 ** zoom
    x = int((lon + 180.0) / 360.0 * n)
    lat_rad = math.radians(lat)
    y = int((1.0 - math.asinh(math.tan(lat_rad)) / math.pi) / 2.0 * n)
    return (min(x, n - 1), min(y, n - 1), zoom)


def tile_bounds(x: int, y: int, zoom: int) -> BoundingBox:
    if not 0 <= zoom <= 22:
        raise ValueError("zoom must be within [0, 22]")
    n = 2 ** zoom
    if not (0 <= x < n and 0 <= y < n):
        raise ValueError("tile coordinates out of range for zoom")

    def lon_of(tx: int) -> float:
        return tx / n * 360.0 - 180.0

    def lat_of(ty: int) -> float:
        return math.degrees(math.atan(math.sinh(math.pi * (1 - 2 * ty / n))))

    return BoundingBox(lon_of(x), lat_of(y + 1), lon_of(x + 1), lat_of(y))


def ground_resolution_m(lat: float, zoom: int) -> float:
    """Web-Mercator ground resolution (metres per pixel, 256px tiles)."""
    if not 0 <= zoom <= 22:
        raise ValueError("zoom must be within [0, 22]")
    return 156543.03392 * math.cos(math.radians(lat)) / (2 ** zoom)
