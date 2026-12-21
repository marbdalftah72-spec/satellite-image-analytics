"""Raster grid algebra over ``list[list[float]]`` grids."""
from __future__ import annotations

import math
from typing import Callable

from .models import Grid
from .utils import clamp, ensure_same_shape, flatten


def map_grid(grid: Grid, fn: Callable[[float], float]) -> Grid:
    ensure_same_shape(grid)
    return [[fn(float(v)) for v in row] for row in grid]


def combine(a: Grid, b: Grid, fn: Callable[[float, float], float]) -> Grid:
    ensure_same_shape(a, b)
    return [[fn(float(x), float(y)) for x, y in zip(ra, rb)] for ra, rb in zip(a, b)]


def add(a: Grid, b: Grid) -> Grid:
    return combine(a, b, lambda x, y: x + y)


def subtract(a: Grid, b: Grid) -> Grid:
    return combine(a, b, lambda x, y: x - y)


def multiply(a: Grid, b: Grid) -> Grid:
    return combine(a, b, lambda x, y: x * y)


def scale(grid: Grid, factor: float) -> Grid:
    return map_grid(grid, lambda v: v * factor)


def offset(grid: Grid, delta: float) -> Grid:
    return map_grid(grid, lambda v: v + delta)


def clip(grid: Grid, low: float, high: float) -> Grid:
    if low > high:
        raise ValueError("low must be <= high")
    return map_grid(grid, lambda v: clamp(v, low, high))


def normalize(grid: Grid) -> Grid:
    """Min-max normalise to [0, 1]; constant grids become zeros."""
    values = flatten(grid)
    lo, hi = min(values), max(values)
    if hi == lo:
        return [[0.0 for _ in row] for row in grid]
    return map_grid(grid, lambda v: (v - lo) / (hi - lo))


def threshold_mask(grid: Grid, threshold: float, above: bool = True) -> list[list[bool]]:
    ensure_same_shape(grid)
    if above:
        return [[v >= threshold for v in row] for row in grid]
    return [[v <= threshold for v in row] for row in grid]


def mask_fraction(mask: list[list[bool]]) -> float:
    total = sum(len(row) for row in mask)
    if total == 0:
        raise ValueError("mask must be non-empty")
    return sum(1 for row in mask for v in row if v) / total


def apply_mask(grid: Grid, mask: list[list[bool]], fill: float = 0.0) -> Grid:
    ensure_same_shape(grid)
    if len(mask) != len(grid) or any(len(m) != len(g) for m, g in zip(mask, grid)):
        raise ValueError("mask shape must match grid shape")
    return [[fill if m else float(v) for v, m in zip(row, mrow)]
            for row, mrow in zip(grid, mask)]


def crop(grid: Grid, top: int, left: int, height: int, width: int) -> Grid:
    rows, cols = ensure_same_shape(grid)
    if top < 0 or left < 0 or height <= 0 or width <= 0:
        raise ValueError("crop origin/size must be valid")
    if top + height > rows or left + width > cols:
        raise ValueError("crop window exceeds grid")
    return [[float(grid[r][c]) for c in range(left, left + width)]
            for r in range(top, top + height)]


def flip_horizontal(grid: Grid) -> Grid:
    ensure_same_shape(grid)
    return [list(reversed(row)) for row in grid]


def flip_vertical(grid: Grid) -> Grid:
    ensure_same_shape(grid)
    return [list(row) for row in reversed(grid)]


def rotate90(grid: Grid) -> Grid:
    """Rotate clockwise."""
    ensure_same_shape(grid)
    return [[float(grid[r][c]) for r in range(len(grid) - 1, -1, -1)]
            for c in range(len(grid[0]))]


def resample_nearest(grid: Grid, new_rows: int, new_cols: int) -> Grid:
    rows, cols = ensure_same_shape(grid)
    if new_rows <= 0 or new_cols <= 0:
        raise ValueError("new dimensions must be positive")
    return [[float(grid[min(rows - 1, int(r * rows / new_rows))]
                         [min(cols - 1, int(c * cols / new_cols))])
             for c in range(new_cols)] for r in range(new_rows)]


def block_mean(grid: Grid, factor: int) -> Grid:
    """Downsample by averaging non-overlapping ``factor`` x ``factor`` blocks."""
    rows, cols = ensure_same_shape(grid)
    if factor <= 0 or rows % factor or cols % factor:
        raise ValueError("factor must evenly divide both dimensions")
    out: Grid = []
    for r in range(0, rows, factor):
        row = []
        for c in range(0, cols, factor):
            vals = [grid[r + dr][c + dc] for dr in range(factor) for dc in range(factor)]
            row.append(sum(vals) / len(vals))
        out.append(row)
    return out


def gradient_magnitude(grid: Grid) -> Grid:
    rows, cols = ensure_same_shape(grid)
    out: Grid = []
    for r in range(rows):
        row = []
        for c in range(cols):
            dx = grid[r][min(cols - 1, c + 1)] - grid[r][max(0, c - 1)]
            dy = grid[min(rows - 1, r + 1)][c] - grid[max(0, r - 1)][c]
            row.append(math.hypot(dx, dy))
        out.append(row)
    return out
