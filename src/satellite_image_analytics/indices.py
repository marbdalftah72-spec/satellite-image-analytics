"""Spectral indices: NDVI, NDWI, NDBI, EVI, SAVI, NDMI."""
from __future__ import annotations

from .models import Grid
from .raster import combine
from .utils import clamp, safe_divide


def _norm_diff(a: float, b: float) -> float:
    return clamp(safe_divide(a - b, a + b), -1.0, 1.0)


def ndvi(red: float, nir: float) -> float:
    """Normalised Difference Vegetation Index."""
    return _norm_diff(nir, red)


def ndwi(green: float, nir: float) -> float:
    """Normalised Difference Water Index (McFeeters)."""
    return _norm_diff(green, nir)


def ndbi(swir: float, nir: float) -> float:
    """Normalised Difference Built-up Index."""
    return _norm_diff(swir, nir)


def ndmi(nir: float, swir: float) -> float:
    """Normalised Difference Moisture Index."""
    return _norm_diff(nir, swir)


def evi(blue: float, red: float, nir: float) -> float:
    """Enhanced Vegetation Index."""
    return clamp(2.5 * safe_divide(nir - red, nir + 6 * red - 7.5 * blue + 1), -1.0, 1.0)


def savi(red: float, nir: float, soil_factor: float = 0.5) -> float:
    """Soil-Adjusted Vegetation Index."""
    if not 0 <= soil_factor <= 1:
        raise ValueError("soil_factor must be within [0, 1]")
    return clamp((1 + soil_factor) * safe_divide(nir - red, nir + red + soil_factor),
                 -1.0, 1.0)


def ndvi_grid(red: Grid, nir: Grid) -> Grid:
    return combine(nir, red, lambda n, r: ndvi(r, n))


def ndwi_grid(green: Grid, nir: Grid) -> Grid:
    return combine(green, nir, ndwi)


def ndbi_grid(swir: Grid, nir: Grid) -> Grid:
    return combine(swir, nir, ndbi)


def ndmi_grid(nir: Grid, swir: Grid) -> Grid:
    return combine(nir, swir, ndmi)


def evi_grid(blue: Grid, red: Grid, nir: Grid) -> Grid:
    from .utils import ensure_same_shape
    rows, cols = ensure_same_shape(blue, red, nir)
    return [[evi(blue[r][c], red[r][c], nir[r][c]) for c in range(cols)]
            for r in range(rows)]


def savi_grid(red: Grid, nir: Grid, soil_factor: float = 0.5) -> Grid:
    return combine(red, nir, lambda r, n: savi(r, n, soil_factor))


def compute_all_indices(bands: dict[str, Grid]) -> dict[str, Grid]:
    """Compute every index the supplied bands support."""
    out: dict[str, Grid] = {}
    if {"red", "nir"} <= bands.keys():
        out["ndvi"] = ndvi_grid(bands["red"], bands["nir"])
        out["savi"] = savi_grid(bands["red"], bands["nir"])
    if {"green", "nir"} <= bands.keys():
        out["ndwi"] = ndwi_grid(bands["green"], bands["nir"])
    if {"swir1", "nir"} <= bands.keys():
        out["ndbi"] = ndbi_grid(bands["swir1"], bands["nir"])
        out["ndmi"] = ndmi_grid(bands["nir"], bands["swir1"])
    if {"blue", "red", "nir"} <= bands.keys():
        out["evi"] = evi_grid(bands["blue"], bands["red"], bands["nir"])
    if not out:
        raise ValueError("bands do not support any spectral index")
    return out


def vegetation_health(ndvi_value: float) -> str:
    if ndvi_value < 0:
        return "water-or-barren"
    if ndvi_value < 0.2:
        return "sparse"
    if ndvi_value < 0.4:
        return "moderate"
    if ndvi_value < 0.6:
        return "healthy"
    return "dense"
