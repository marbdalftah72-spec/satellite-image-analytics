"""ASCII maps and SVG heatmaps (no imaging libraries needed)."""
from __future__ import annotations

import html

from .classification import LABEL_COLORS
from .models import Grid
from .raster import normalize
from .utils import ensure_same_shape

ASCII_RAMP = " .:-=+*#%@"
LABEL_CHARS = {"water": "~", "vegetation": "V", "built_up": "#",
               "bare_soil": ".", "snow_ice": "*", "unknown": "?"}


def ascii_map(grid: Grid, ramp: str = ASCII_RAMP) -> str:
    if len(ramp) < 2:
        raise ValueError("ramp needs at least 2 characters")
    norm = normalize(grid)
    return "\n".join("".join(ramp[min(len(ramp) - 1, int(v * len(ramp)))] for v in row)
                     for row in norm)


def ascii_class_map(labels: list[list[str]]) -> str:
    return "\n".join("".join(LABEL_CHARS.get(label, "?") for label in row)
                     for row in labels)


def _lerp_color(low: tuple[int, int, int], high: tuple[int, int, int], t: float) -> str:
    rgb = tuple(round(low[i] + (high[i] - low[i]) * t) for i in range(3))
    return f"rgb({rgb[0]},{rgb[1]},{rgb[2]})"


def svg_heatmap(grid: Grid, title: str = "Heatmap", cell: int = 24,
                low: tuple[int, int, int] = (254, 249, 195),
                high: tuple[int, int, int] = (22, 101, 52)) -> str:
    rows, cols = ensure_same_shape(grid)
    if cell <= 0:
        raise ValueError("cell must be positive")
    norm = normalize(grid)
    width, height = cols * cell, rows * cell + 28
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
             f'viewBox="0 0 {width} {height}">',
             f'<text x="4" y="18" font-family="sans-serif" font-size="14">'
             f'{html.escape(title)}</text>']
    for r in range(rows):
        for c in range(cols):
            parts.append(f'<rect x="{c * cell}" y="{28 + r * cell}" width="{cell}" '
                         f'height="{cell}" fill="{_lerp_color(low, high, norm[r][c])}">'
                         f'<title>{grid[r][c]:.4f}</title></rect>')
    parts.append("</svg>")
    return "\n".join(parts)


def svg_class_map(labels: list[list[str]], title: str = "Land cover", cell: int = 24) -> str:
    if not labels or not labels[0]:
        raise ValueError("labels must be non-empty")
    rows, cols = len(labels), len(labels[0])
    width, height = cols * cell, rows * cell + 28
    parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}">',
             f'<text x="4" y="18" font-family="sans-serif" font-size="14">'
             f'{html.escape(title)}</text>']
    for r in range(rows):
        for c in range(cols):
            color = LABEL_COLORS.get(labels[r][c], LABEL_COLORS["unknown"])
            parts.append(f'<rect x="{c * cell}" y="{28 + r * cell}" width="{cell}" '
                         f'height="{cell}" fill="{color}"><title>{labels[r][c]}</title></rect>')
    parts.append("</svg>")
    return "\n".join(parts)


def legend_text() -> str:
    return "\n".join(f"{LABEL_CHARS[label]}  {label}" for label in LABEL_CHARS)
