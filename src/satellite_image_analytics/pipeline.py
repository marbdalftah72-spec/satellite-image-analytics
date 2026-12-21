"""End-to-end analysis pipeline for one scene (and scene pairs)."""
from __future__ import annotations

from typing import Any

from .alerts import AlertRule, default_rules, evaluate_rules
from .change_detection import change_summary, class_transitions
from .classification import classification_summary, classify_grid
from .cloud import cloud_summary
from .config import AnalyticsConfig
from .indices import compute_all_indices, vegetation_health
from .models import Scene
from .raster import combine
from .statistics import grid_stats, histogram


class AnalysisPipeline:
    """indices -> cloud -> classification -> statistics -> alerts."""

    def __init__(self, config: AnalyticsConfig | None = None,
                 rules: list[AlertRule] | None = None) -> None:
        self.config = config or AnalyticsConfig()
        self.rules = rules if rules is not None else default_rules()

    def analyze(self, scene: Scene) -> dict[str, Any]:
        indices = compute_all_indices(scene.bands)
        index_stats = {name: grid_stats(grid) for name, grid in indices.items()}

        cloud: dict[str, Any] = {"available": False}
        if scene.has_bands("blue", "green", "red", "nir"):
            cloud = {"available": True, **cloud_summary(
                scene.band("blue"), scene.band("green"),
                scene.band("red"), scene.band("nir"))}

        classification: dict[str, Any] = {"available": False}
        labels: list[list[str]] | None = None
        if {"ndvi", "ndwi", "ndbi"} <= indices.keys():
            brightness = None
            if scene.has_bands("blue", "green", "red"):
                brightness = combine(scene.band("blue"), scene.band("red"),
                                     lambda a, b: (a + b) / 2)
            labels = classify_grid(indices["ndvi"], indices["ndwi"],
                                   indices["ndbi"], brightness)
            classification = {"available": True, "labels": labels,
                              **classification_summary(labels, scene.resolution_m)}

        metrics: dict[str, float] = {}
        if "ndvi" in index_stats:
            metrics["ndvi_mean"] = float(index_stats["ndvi"]["mean"])
        if cloud.get("available"):
            metrics["cloud_percent"] = float(cloud["cloud_percent"])
        if classification.get("available"):
            metrics["water_fraction"] = classification["fractions"]["water"]
            metrics["vegetation_fraction"] = classification["fractions"]["vegetation"]

        return {
            "scene": scene.summary(),
            "indices": index_stats,
            "index_grids": indices,
            "ndvi_health": vegetation_health(metrics["ndvi_mean"]) if "ndvi_mean" in metrics else None,
            "ndvi_histogram": histogram(indices["ndvi"], self.config.histogram_bins)
                              if "ndvi" in indices else [],
            "cloud": cloud,
            "classification": classification,
            "metrics": metrics,
            "alerts": evaluate_rules(self.rules, metrics),
        }

    def compare(self, before: Scene, after: Scene) -> dict[str, Any]:
        if before.shape != after.shape:
            raise ValueError("scenes must share a shape for comparison")
        before_idx = compute_all_indices(before.bands)
        after_idx = compute_all_indices(after.bands)
        if "ndvi" not in before_idx or "ndvi" not in after_idx:
            raise ValueError("both scenes need red+nir bands for NDVI comparison")
        change = change_summary(before_idx["ndvi"], after_idx["ndvi"],
                                self.config.change_threshold)
        result: dict[str, Any] = {
            "before": before.scene_id, "after": after.scene_id,
            "ndvi_change": change,
            "alerts": evaluate_rules(self.rules,
                                     {"changed_fraction": change["changed_fraction"]}),
        }
        before_res, after_res = self.analyze(before), self.analyze(after)
        if (before_res["classification"].get("available")
                and after_res["classification"].get("available")):
            result["class_transitions"] = class_transitions(
                before_res["classification"]["labels"],
                after_res["classification"]["labels"])
        return result
