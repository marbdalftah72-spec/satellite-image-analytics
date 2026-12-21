"""Shared numeric and text helpers."""
from __future__ import annotations

import re
from datetime import date
from typing import Iterable, Iterator, Sequence, TypeVar

T = TypeVar("T")


def clamp(value: float, low: float, high: float) -> float:
    if low > high:
        raise ValueError("low must be <= high")
    return max(low, min(high, value))


def safe_divide(numerator: float, denominator: float, default: float = 0.0) -> float:
    """Divide, returning ``default`` for a (near-)zero denominator."""
    if abs(denominator) < 1e-12:
        return default
    return numerator / denominator


def chunked(items: Sequence[T], size: int) -> Iterator[list[T]]:
    if size <= 0:
        raise ValueError("size must be positive")
    for start in range(0, len(items), size):
        yield list(items[start:start + size])


def slugify(text: str) -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", text.strip().lower()).strip("-")
    return slug or "untitled"


def format_bytes(num: int) -> str:
    if num < 0:
        raise ValueError("num must be non-negative")
    units = ["B", "KB", "MB", "GB", "TB"]
    value = float(num)
    for unit in units:
        if value < 1024 or unit == units[-1]:
            return f"{value:.1f} {unit}" if unit != "B" else f"{int(value)} B"
        value /= 1024
    return f"{value:.1f} TB"  # pragma: no cover


def parse_date(value: str) -> date:
    """Parse an ISO ``YYYY-MM-DD`` date, raising ValueError otherwise."""
    if not isinstance(value, str):
        raise ValueError("date must be a string")
    try:
        return date.fromisoformat(value.strip())
    except ValueError as exc:
        raise ValueError(f"invalid ISO date: {value!r}") from exc


def round_grid(grid: list[list[float]], digits: int = 4) -> list[list[float]]:
    return [[round(float(v), digits) for v in row] for row in grid]


def flatten(grid: Iterable[Iterable[float]]) -> list[float]:
    return [float(v) for row in grid for v in row]


def ensure_same_shape(*grids: list[list[float]]) -> tuple[int, int]:
    """Validate that grids are rectangular and share a shape; return (rows, cols)."""
    if not grids:
        raise ValueError("at least one grid is required")
    shapes = []
    for grid in grids:
        if not grid or not grid[0]:
            raise ValueError("grid must be non-empty")
        width = len(grid[0])
        if any(len(row) != width for row in grid):
            raise ValueError("grid rows must all have the same length")
        shapes.append((len(grid), width))
    if len(set(shapes)) != 1:
        raise ValueError(f"grid shapes differ: {shapes}")
    return shapes[0]
