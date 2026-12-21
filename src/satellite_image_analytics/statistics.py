"""Descriptive statistics for grids and value series."""
from __future__ import annotations

import math
from typing import Iterable

from .models import Grid
from .utils import flatten


def _values(data: Grid | Iterable[float]) -> list[float]:
    vals = flatten(data) if data and isinstance(next(iter(data), None), (list, tuple)) else [float(v) for v in data]  # type: ignore[arg-type]
    if not vals:
        raise ValueError("no values supplied")
    return vals


def mean(data: Grid | Iterable[float]) -> float:
    vals = _values(data)
    return sum(vals) / len(vals)


def median(data: Grid | Iterable[float]) -> float:
    vals = sorted(_values(data))
    mid = len(vals) // 2
    return vals[mid] if len(vals) % 2 else (vals[mid - 1] + vals[mid]) / 2


def variance(data: Grid | Iterable[float], sample: bool = False) -> float:
    vals = _values(data)
    if sample and len(vals) < 2:
        raise ValueError("sample variance needs at least 2 values")
    mu = sum(vals) / len(vals)
    denom = len(vals) - 1 if sample else len(vals)
    return sum((v - mu) ** 2 for v in vals) / denom


def stdev(data: Grid | Iterable[float], sample: bool = False) -> float:
    return math.sqrt(variance(data, sample=sample))


def percentile(data: Grid | Iterable[float], pct: float) -> float:
    if not 0 <= pct <= 100:
        raise ValueError("pct must be within [0, 100]")
    vals = sorted(_values(data))
    if len(vals) == 1:
        return vals[0]
    rank = pct / 100 * (len(vals) - 1)
    low, high = math.floor(rank), math.ceil(rank)
    if low == high:
        return vals[int(rank)]
    return vals[low] + (vals[high] - vals[low]) * (rank - low)


def histogram(data: Grid | Iterable[float], bins: int = 10) -> list[dict[str, float | int]]:
    if bins <= 0:
        raise ValueError("bins must be positive")
    vals = _values(data)
    lo, hi = min(vals), max(vals)
    if lo == hi:
        return [{"low": lo, "high": hi, "count": len(vals)}]
    width = (hi - lo) / bins
    counts = [0] * bins
    for v in vals:
        idx = min(bins - 1, int((v - lo) / width))
        counts[idx] += 1
    return [{"low": lo + i * width, "high": lo + (i + 1) * width, "count": counts[i]}
            for i in range(bins)]


def correlation(a: Iterable[float], b: Iterable[float]) -> float:
    xs, ys = [float(v) for v in a], [float(v) for v in b]
    if len(xs) != len(ys) or len(xs) < 2:
        raise ValueError("series must have equal length >= 2")
    mx, my = mean(xs), mean(ys)
    num = sum((x - mx) * (y - my) for x, y in zip(xs, ys))
    den = math.sqrt(sum((x - mx) ** 2 for x in xs) * sum((y - my) ** 2 for y in ys))
    return num / den if den else 0.0


def grid_stats(grid: Grid) -> dict[str, float | int]:
    vals = _values(grid)
    return {
        "count": len(vals), "mean": mean(vals), "median": median(vals),
        "min": min(vals), "max": max(vals), "stdev": stdev(vals),
        "p10": percentile(vals, 10), "p25": percentile(vals, 25),
        "p75": percentile(vals, 75), "p90": percentile(vals, 90),
        "sum": sum(vals),
    }


def zscores(values: Iterable[float]) -> list[float]:
    vals = _values(list(values))
    sd = stdev(vals)
    if sd == 0:
        return [0.0 for _ in vals]
    mu = mean(vals)
    return [(v - mu) / sd for v in vals]
