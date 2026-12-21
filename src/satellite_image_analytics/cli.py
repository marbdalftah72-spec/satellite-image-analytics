"""Command-line interface.

Examples:
    python -m satellite_image_analytics.cli demo
    python -m satellite_image_analytics.cli indices --red 0.08 --nir 0.45
    python -m satellite_image_analytics.cli analyze --size 12
    python -m satellite_image_analytics.cli search --max-cloud 20
    python -m satellite_image_analytics.cli report --format html --out report.html
"""
from __future__ import annotations

import argparse
import json
import sys
from typing import Sequence

from . import indices as idx
from .api import SatelliteAnalyticsAPI
from .models import make_sample_scene
from .persistence import save_text
from .reporting import text_summary
from .visualization import ascii_class_map, ascii_map


def _demo_api(size: int = 8) -> SatelliteAnalyticsAPI:
    api = SatelliteAnalyticsAPI()
    api.ingest_scene(make_sample_scene("SAMPLE-2026-06", acquired="2026-06-15", size=size))
    api.ingest_scene(make_sample_scene("SAMPLE-2026-07", acquired="2026-07-15",
                                       size=size, vegetation_shift=0.05))
    cloudy = make_sample_scene("SAMPLE-CLOUDY", sensor="Landsat-9",
                               acquired="2026-07-20", size=size)
    cloudy.cloud_cover = 72.0
    api.ingest_scene(cloudy)
    return api


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="satellite-analytics",
                                     description="Satellite image analytics (stdlib only)")
    sub = parser.add_subparsers(dest="command", required=True)

    demo = sub.add_parser("demo", help="run the full pipeline on sample scenes")
    demo.add_argument("--size", type=int, default=8)

    ind = sub.add_parser("indices", help="compute spectral indices for one pixel")
    ind.add_argument("--blue", type=float, default=0.05)
    ind.add_argument("--green", type=float, default=0.12)
    ind.add_argument("--red", type=float, required=True)
    ind.add_argument("--nir", type=float, required=True)
    ind.add_argument("--swir", type=float, default=0.20)

    analyze = sub.add_parser("analyze", help="analyse a generated sample scene")
    analyze.add_argument("--size", type=int, default=8)
    analyze.add_argument("--json", action="store_true", help="emit JSON metrics")

    search = sub.add_parser("search", help="search the demo catalog")
    search.add_argument("--sensor", default=None)
    search.add_argument("--max-cloud", type=float, default=None)
    search.add_argument("--start", default=None)
    search.add_argument("--end", default=None)

    report = sub.add_parser("report", help="export a report for a sample scene")
    report.add_argument("--format", choices=["markdown", "html", "text", "csv"],
                        default="markdown")
    report.add_argument("--out", default=None, help="write to this path instead of stdout")

    sub.add_parser("health", help="print service health as JSON")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    args = build_parser().parse_args(argv)

    if args.command == "health":
        print(json.dumps(_demo_api().health(), indent=2))
        return 0

    if args.command == "indices":
        values = {
            "ndvi": idx.ndvi(args.red, args.nir),
            "ndwi": idx.ndwi(args.green, args.nir),
            "ndbi": idx.ndbi(args.swir, args.nir),
            "ndmi": idx.ndmi(args.nir, args.swir),
            "evi": idx.evi(args.blue, args.red, args.nir),
            "savi": idx.savi(args.red, args.nir),
            "vegetation_health": idx.vegetation_health(idx.ndvi(args.red, args.nir)),
        }
        print(json.dumps(values, indent=2))
        return 0

    if args.command == "demo":
        api = _demo_api(args.size)
        result = api.pipeline.analyze(api.catalog.get("SAMPLE-2026-06"))
        print(text_summary(result))
        print("\nNDVI map:\n" + ascii_map(result["index_grids"]["ndvi"]))
        print("\nLand cover:\n" + ascii_class_map(result["classification"]["labels"]))
        comparison = api.compare_scenes("SAMPLE-2026-06", "SAMPLE-2026-07")
        change = comparison["ndvi_change"]
        print(f"\nNDVI change Jun->Jul: mean diff {change['diff_stats']['mean']:.4f}, "
              f"changed fraction {change['changed_fraction']:.3f}")
        print("Catalog:", json.dumps(api.catalog_summary()))
        return 0

    if args.command == "analyze":
        api = _demo_api(args.size)
        if args.json:
            print(json.dumps(api.analyze_scene("SAMPLE-2026-06"),
                             indent=2, default=str))
        else:
            result = api.pipeline.analyze(api.catalog.get("SAMPLE-2026-06"))
            print(text_summary(result))
        return 0

    if args.command == "search":
        api = _demo_api()
        hits = api.search_scenes(sensor=args.sensor, start=args.start,
                                 end=args.end, max_cloud=args.max_cloud)
        for hit in hits:
            print(f"{hit['scene_id']}  {hit['sensor']}  {hit['acquired']}  "
                  f"cloud={hit['cloud_cover']}%")
        print(f"{len(hits)} scene(s) matched")
        return 0

    if args.command == "report":
        api = _demo_api()
        text = api.export_report("SAMPLE-2026-06", fmt=args.format)
        if args.out:
            path = save_text(text, args.out)
            print(f"wrote {path} ({len(text)} chars)")
        else:
            print(text)
        return 0

    return 2  # pragma: no cover


if __name__ == "__main__":
    sys.exit(main())
