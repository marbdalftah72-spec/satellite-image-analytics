"""In-memory scene catalog with filtered search."""
from __future__ import annotations

from .models import BoundingBox, Scene
from .utils import parse_date


class Catalog:
    def __init__(self) -> None:
        self._scenes: dict[str, Scene] = {}

    def __len__(self) -> int:
        return len(self._scenes)

    def __contains__(self, scene_id: str) -> bool:
        return scene_id in self._scenes

    def add(self, scene: Scene, replace: bool = False) -> Scene:
        if scene.scene_id in self._scenes and not replace:
            raise ValueError(f"scene {scene.scene_id} already in catalog")
        self._scenes[scene.scene_id] = scene
        return scene

    def get(self, scene_id: str) -> Scene:
        try:
            return self._scenes[scene_id]
        except KeyError as exc:
            raise KeyError(f"scene not found: {scene_id}") from exc

    def remove(self, scene_id: str) -> Scene:
        scene = self.get(scene_id)
        del self._scenes[scene_id]
        return scene

    def all(self) -> list[Scene]:
        return sorted(self._scenes.values(), key=lambda s: (s.acquired, s.scene_id))

    def sensors(self) -> list[str]:
        return sorted({s.sensor for s in self._scenes.values()})

    def search(self, sensor: str | None = None, start: str | None = None,
               end: str | None = None, max_cloud: float | None = None,
               bbox: BoundingBox | None = None,
               required_bands: tuple[str, ...] = ()) -> list[Scene]:
        if start and end and parse_date(start) > parse_date(end):
            raise ValueError("start must be <= end")
        results = []
        for scene in self.all():
            if sensor and scene.sensor.lower() != sensor.lower():
                continue
            if start and parse_date(scene.acquired) < parse_date(start):
                continue
            if end and parse_date(scene.acquired) > parse_date(end):
                continue
            if max_cloud is not None and scene.cloud_cover > max_cloud:
                continue
            if bbox is not None and not scene.bbox.intersects(bbox):
                continue
            if required_bands and not scene.has_bands(*required_bands):
                continue
            results.append(scene)
        return results

    def summary(self) -> dict:
        scenes = self.all()
        return {
            "scene_count": len(scenes), "sensors": self.sensors(),
            "earliest": scenes[0].acquired if scenes else None,
            "latest": scenes[-1].acquired if scenes else None,
            "mean_cloud_cover": (sum(s.cloud_cover for s in scenes) / len(scenes)
                                 if scenes else 0.0),
        }
