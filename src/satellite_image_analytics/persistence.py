"""JSON / CSV persistence for catalogs, scenes, and statistics."""
from __future__ import annotations

import csv
import io
import json
from pathlib import Path
from typing import Any

from .catalog import Catalog
from .models import Scene
from .validation import require_valid_scene_dict


def scene_to_json(scene: Scene, indent: int = 2) -> str:
    return json.dumps(scene.to_dict(), indent=indent, sort_keys=True)


def scene_from_json(text: str) -> Scene:
    return require_valid_scene_dict(json.loads(text))


def save_catalog(catalog: Catalog, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    payload = {"scenes": [scene.to_dict() for scene in catalog.all()]}
    target.write_text(json.dumps(payload, indent=2, sort_keys=True), encoding="utf-8")
    return target


def load_catalog(path: str | Path) -> Catalog:
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    catalog = Catalog()
    for entry in data.get("scenes", []):
        catalog.add(require_valid_scene_dict(entry))
    return catalog


def stats_to_csv(stats: dict[str, dict[str, Any]]) -> str:
    """Flatten ``{index: {stat: value}}`` into CSV text."""
    if not stats:
        raise ValueError("stats must be non-empty")
    columns = sorted({key for values in stats.values() for key in values})
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(["index", *columns])
    for name in sorted(stats):
        writer.writerow([name, *[stats[name].get(col, "") for col in columns]])
    return buffer.getvalue()


def save_text(text: str, path: str | Path) -> Path:
    target = Path(path)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(text, encoding="utf-8")
    return target
