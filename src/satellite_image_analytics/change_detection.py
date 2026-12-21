"""Before/after change detection."""
from __future__ import annotations

from collections import Counter

from .models import Grid
from .raster import mask_fraction, subtract
from .statistics import grid_stats
from .utils import ensure_same_shape


def diff_grid(before: Grid, after: Grid) -> Grid:
    """``after - before`` per pixel."""
    return subtract(after, before)


def change_mask(before: Grid, after: Grid, threshold: float = 0.1) -> list[list[bool]]:
    if threshold < 0:
        raise ValueError("threshold must be non-negative")
    diff = diff_grid(before, after)
    return [[abs(v) >= threshold for v in row] for row in diff]


def gain_loss(before: Grid, after: Grid, threshold: float = 0.1) -> dict[str, float]:
    diff = diff_grid(before, after)
    flat = [v for row in diff for v in row]
    n = len(flat)
    return {
        "gain_fraction": sum(1 for v in flat if v >= threshold) / n,
        "loss_fraction": sum(1 for v in flat if v <= -threshold) / n,
        "stable_fraction": sum(1 for v in flat if abs(v) < threshold) / n,
    }


def change_summary(before: Grid, after: Grid, threshold: float = 0.1) -> dict:
    diff = diff_grid(before, after)
    mask = change_mask(before, after, threshold)
    return {
        "threshold": threshold,
        "changed_fraction": mask_fraction(mask),
        "diff_stats": grid_stats(diff),
        **gain_loss(before, after, threshold),
    }


def class_transitions(before: list[list[str]], after: list[list[str]]) -> dict[str, int]:
    if len(before) != len(after) or any(len(a) != len(b) for a, b in zip(before, after)):
        raise ValueError("label grids must share a shape")
    counter: Counter[str] = Counter()
    for brow, arow in zip(before, after):
        for b, a in zip(brow, arow):
            if b != a:
                counter[f"{b}->{a}"] += 1
    return dict(counter.most_common())


def magnitude_grid(before: Grid, after: Grid) -> Grid:
    ensure_same_shape(before, after)
    return [[abs(a - b) for a, b in zip(arow, brow)]
            for arow, brow in zip(after, before)]
