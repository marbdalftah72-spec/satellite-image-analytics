"""End-to-end example: ingest, analyse, compare, report, persist."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from satellite_image_analytics import SatelliteAnalyticsAPI, make_sample_scene
from satellite_image_analytics.persistence import save_catalog, load_catalog
from satellite_image_analytics.visualization import ascii_class_map, svg_heatmap


def main() -> None:
    api = SatelliteAnalyticsAPI()
    api.ingest_scene(make_sample_scene("DEMO-JUN", acquired="2026-06-15", size=10))
    api.ingest_scene(make_sample_scene("DEMO-JUL", acquired="2026-07-15", size=10,
                                       vegetation_shift=0.06))
    print("Health:", api.health())
    result = api.pipeline.analyze(api.catalog.get("DEMO-JUN"))
    print("Mean NDVI:", round(result["metrics"]["ndvi_mean"], 4),
          "| health:", result["ndvi_health"])
    print("Land-cover fractions:",
          {k: round(v, 3) for k, v in result["classification"]["fractions"].items() if v})
    print(ascii_class_map(result["classification"]["labels"]))
    comparison = api.compare_scenes("DEMO-JUN", "DEMO-JUL")
    print("Changed fraction:", round(comparison["ndvi_change"]["changed_fraction"], 3))
    print("NDVI time series:", api.ndvi_time_series())
    print("SVG heatmap bytes:", len(svg_heatmap(result["index_grids"]["ndvi"], "NDVI")))
    out = Path(__file__).with_name("demo_catalog.json")
    save_catalog(api.catalog, out)
    print("Reloaded scenes:", len(load_catalog(out)))
    print("\n--- Markdown report (first lines) ---")
    print("\n".join(api.export_report("DEMO-JUN").splitlines()[:12]))


if __name__ == "__main__":
    main()
