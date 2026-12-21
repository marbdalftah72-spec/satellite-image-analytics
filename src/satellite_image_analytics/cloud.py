"""Cloud detection and masking."""
from __future__ import annotations

from .models import Grid
from .raster import apply_mask, mask_fraction
from .utils import ensure_same_shape


def is_cloud_pixel(blue: float, green: float, red: float, nir: float,
                   brightness_threshold: float = 0.55,
                   whiteness_threshold: float = 0.12) -> bool:
    """Bright and spectrally flat pixels are treated as cloud."""
    visible = (blue, green, red)
    brightness = sum(visible) / 3
    whiteness = max(visible) - min(visible)
    return brightness >= brightness_threshold and whiteness <= whiteness_threshold and nir >= 0.4


def cloud_mask(blue: Grid, green: Grid, red: Grid, nir: Grid,
               brightness_threshold: float = 0.55) -> list[list[bool]]:
    rows, cols = ensure_same_shape(blue, green, red, nir)
    return [[is_cloud_pixel(blue[r][c], green[r][c], red[r][c], nir[r][c],
                             brightness_threshold)
             for c in range(cols)] for r in range(rows)]


def cloud_fraction(blue: Grid, green: Grid, red: Grid, nir: Grid,
                   brightness_threshold: float = 0.55) -> float:
    return mask_fraction(cloud_mask(blue, green, red, nir, brightness_threshold))


def mask_clouds(grid: Grid, mask: list[list[bool]], fill: float = 0.0) -> Grid:
    return apply_mask(grid, mask, fill=fill)


def clear_sky_fraction(mask: list[list[bool]]) -> float:
    return 1.0 - mask_fraction(mask)


def cloud_summary(blue: Grid, green: Grid, red: Grid, nir: Grid) -> dict[str, float | int]:
    mask = cloud_mask(blue, green, red, nir)
    cloudy = sum(1 for row in mask for v in row if v)
    total = sum(len(row) for row in mask)
    return {
        "cloud_pixels": cloudy, "total_pixels": total,
        "cloud_fraction": cloudy / total if total else 0.0,
        "cloud_percent": 100.0 * cloudy / total if total else 0.0,
        "clear_sky_fraction": 1.0 - (cloudy / total if total else 0.0),
    }
