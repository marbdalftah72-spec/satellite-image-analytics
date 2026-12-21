"""Temporal analysis of per-scene metric series."""
from __future__ import annotations

from collections import defaultdict

from .statistics import mean, stdev, zscores
from .utils import parse_date


def moving_average(values: list[float], window: int = 3) -> list[float]:
    if window <= 0:
        raise ValueError("window must be positive")
    if window > len(values):
        raise ValueError("window larger than series")
    return [mean(values[i:i + window]) for i in range(len(values) - window + 1)]


def linear_trend(values: list[float]) -> dict[str, float]:
    """Least-squares slope/intercept against index, plus total change."""
    if len(values) < 2:
        raise ValueError("trend needs at least 2 values")
    xs = list(range(len(values)))
    mx, my = mean(xs), mean(values)
    den = sum((x - mx) ** 2 for x in xs)
    slope = sum((x - mx) * (y - my) for x, y in zip(xs, values)) / den if den else 0.0
    intercept = my - slope * mx
    return {"slope": slope, "intercept": intercept,
            "total_change": values[-1] - values[0],
            "direction": "increasing" if slope > 1e-9 else
                         "decreasing" if slope < -1e-9 else "flat"}  # type: ignore[dict-item]


def anomalies(values: list[float], z_threshold: float = 2.0) -> list[int]:
    if z_threshold <= 0:
        raise ValueError("z_threshold must be positive")
    return [i for i, z in enumerate(zscores(values)) if abs(z) >= z_threshold]


def monthly_aggregate(dated: list[tuple[str, float]]) -> dict[str, float]:
    buckets: dict[str, list[float]] = defaultdict(list)
    for day, value in dated:
        parsed = parse_date(day)
        buckets[f"{parsed.year:04d}-{parsed.month:02d}"].append(float(value))
    return {key: mean(vals) for key, vals in sorted(buckets.items())}


def peaks_and_troughs(values: list[float]) -> dict[str, list[int]]:
    peaks, troughs = [], []
    for i in range(1, len(values) - 1):
        if values[i] > values[i - 1] and values[i] > values[i + 1]:
            peaks.append(i)
        elif values[i] < values[i - 1] and values[i] < values[i + 1]:
            troughs.append(i)
    return {"peaks": peaks, "troughs": troughs}


def series_summary(dated: list[tuple[str, float]]) -> dict:
    if not dated:
        raise ValueError("series must be non-empty")
    ordered = sorted(dated, key=lambda item: parse_date(item[0]))
    values = [v for _, v in ordered]
    return {
        "count": len(values), "start": ordered[0][0], "end": ordered[-1][0],
        "mean": mean(values), "stdev": stdev(values) if len(values) > 1 else 0.0,
        "min": min(values), "max": max(values),
        "trend": linear_trend(values) if len(values) > 1 else None,
        "monthly": monthly_aggregate(ordered),
        "anomaly_indices": anomalies(values) if len(values) > 2 else [],
    }
