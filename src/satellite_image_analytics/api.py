"""API-like service layer mirroring a REST resource model.

Each method corresponds to an endpoint a web deployment would expose
(``POST /scenes``, ``GET /scenes``, ``GET /scenes/{id}/analysis`` ...),
returning plain JSON-serialisable dictionaries (grids/labels excluded
unless explicitly requested) so it can sit behind any HTTP framework.
"""
from __future__ import annotations

from typing import Any

from .catalog import Catalog
from .config import AnalyticsConfig
from .models import BoundingBox, Scene
from .persistence import stats_to_csv
from .pipeline import AnalysisPipeline
from .reporting import html_report, markdown_report, text_summary
from .time_series import series_summary
from .validation import require_valid_scene_dict


class SatelliteAnalyticsAPI:
    def __init__(self, config: AnalyticsConfig | None = None) -> None:
        self.catalog = Catalog()
        self.pipeline = AnalysisPipeline(config)

    # -- meta ------------------------------------------------------------
    def health(self) -> dict[str, Any]:
        return {"status": "ok", "service": "satellite-image-analytics",
                "version": "1.0.0", "scenes": len(self.catalog)}

    # -- scenes ----------------------------------------------------------
    def ingest_scene(self, scene: Scene | dict[str, Any], replace: bool = False) -> dict[str, Any]:
        parsed = scene if isinstance(scene, Scene) else require_valid_scene_dict(scene)
        self.catalog.add(parsed, replace=replace)
        return parsed.summary()

    def list_scenes(self) -> list[dict[str, Any]]:
        return [scene.summary() for scene in self.catalog.all()]

    def get_scene(self, scene_id: str) -> dict[str, Any]:
        return self.catalog.get(scene_id).summary()

    def delete_scene(self, scene_id: str) -> dict[str, Any]:
        return {"deleted": self.catalog.remove(scene_id).scene_id}

    def search_scenes(self, sensor: str | None = None, start: str | None = None,
                      end: str | None = None, max_cloud: float | None = None,
                      bbox: dict[str, float] | None = None) -> list[dict[str, Any]]:
        box = BoundingBox.from_dict(bbox) if bbox else None
        return [s.summary() for s in self.catalog.search(
            sensor=sensor, start=start, end=end, max_cloud=max_cloud, bbox=box)]

    def catalog_summary(self) -> dict[str, Any]:
        return self.catalog.summary()

    # -- analysis --------------------------------------------------------
    def analyze_scene(self, scene_id: str, include_grids: bool = False) -> dict[str, Any]:
        result = self.pipeline.analyze(self.catalog.get(scene_id))
        if not include_grids:
            result = {k: v for k, v in result.items() if k != "index_grids"}
            cls = dict(result["classification"])
            cls.pop("labels", None)
            result["classification"] = cls
        return result

    def compare_scenes(self, before_id: str, after_id: str) -> dict[str, Any]:
        return self.pipeline.compare(self.catalog.get(before_id),
                                     self.catalog.get(after_id))

    def ndvi_time_series(self, scene_ids: list[str] | None = None) -> dict[str, Any]:
        scenes = ([self.catalog.get(sid) for sid in scene_ids]
                  if scene_ids else self.catalog.all())
        dated = []
        for scene in scenes:
            result = self.pipeline.analyze(scene)
            if "ndvi_mean" in result["metrics"]:
                dated.append((scene.acquired, result["metrics"]["ndvi_mean"]))
        if not dated:
            raise ValueError("no scenes with NDVI available")
        return series_summary(dated)

    def export_report(self, scene_id: str, fmt: str = "markdown") -> str:
        result = self.pipeline.analyze(self.catalog.get(scene_id))
        if fmt == "markdown":
            return markdown_report(result)
        if fmt == "html":
            return html_report(result)
        if fmt == "text":
            return text_summary(result)
        if fmt == "csv":
            return stats_to_csv(result["indices"])
        raise ValueError(f"unsupported report format: {fmt}")
