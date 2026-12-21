# Satellite Image Analytics

A runnable **Python standard-library-only** platform for analysing
multispectral satellite imagery: spectral indices, land-cover classification,
cloud masking, change detection, time-series analysis, catalog search,
threshold alerts, reporting, persistence, an API-like service layer, and a CLI.

No third-party packages, no network access, and no external data are required.
Imagery is represented as plain numeric grids (`list[list[float]]`) per spectral
band, which makes the whole system deterministic, testable, and easy to embed
in larger pipelines or to adapt to real raster readers later.

## Features

- **Scene model** — validated `Scene` / `BoundingBox` dataclasses with bands,
  sensor, acquisition date, cloud cover, and ground resolution.
- **Geodesy** — haversine distance, bounding-box area / containment /
  intersection, Web-Mercator tile maths.
- **Raster algebra** — add, subtract, scale, clip, normalise, crop, flip,
  rotate, nearest-neighbour resample, gradient magnitude.
- **Spectral indices** — NDVI, NDWI, NDBI, EVI, SAVI, NDMI (scalar and grid).
- **Classification** — rule-based land-cover labelling (water, vegetation,
  built-up, bare soil, snow/ice, unknown) with area fractions.
- **Cloud masking** — brightness / whiteness masks, cloud fraction, masking
  grids with a fill value.
- **Change detection** — grid differencing, change masks, gain/loss summaries,
  before/after classification transitions.
- **Statistics** — mean, median, variance, percentiles, histograms,
  correlation, full per-grid summary dictionaries.
- **Time series** — moving averages, linear trend, z-score anomalies,
  monthly aggregation, peak/trough detection.
- **Catalog** — in-memory scene catalog with sensor / date / cloud-cover /
  bounding-box search and sorting.
- **Alerts** — threshold rules evaluated against analysis metrics.
- **Pipeline** — one-call processing: indices → cloud → classification →
  statistics → alerts.
- **API-like interface** — `SatelliteAnalyticsAPI` service object mirroring a
  REST resource model (ingest, list, search, analyse, compare, export).
- **Reporting & visualisation** — Markdown / HTML / plain-text reports,
  ASCII maps, SVG heatmaps with legends.
- **Persistence** — JSON catalog save/load, CSV statistics export.
- **CLI** — `demo`, `indices`, `analyze`, `search`, and `report` subcommands.

## Quick start

```bash
cd project50-satellite-image-analytics
PYTHONPATH=src python3 -m satellite_image_analytics.cli demo
PYTHONPATH=src python3 -m satellite_image_analytics.cli indices --red 0.08 --nir 0.45 --green 0.12 --swir 0.20 --blue 0.05
PYTHONPATH=src python3 -m satellite_image_analytics.cli analyze
PYTHONPATH=src python3 -m satellite_image_analytics.cli search --max-cloud 20
PYTHONPATH=src python3 -m satellite_image_analytics.cli report --format markdown
PYTHONPATH=src python3 examples/demo.py
```

## Python API

```python
from satellite_image_analytics import SatelliteAnalyticsAPI, make_sample_scene

api = SatelliteAnalyticsAPI()
scene = make_sample_scene(scene_id="S2-2026-001", sensor="Sentinel-2")
api.ingest_scene(scene)
result = api.analyze_scene("S2-2026-001")
print(result["indices"]["ndvi"]["mean"])
print(result["classification"]["fractions"])
print(api.export_report("S2-2026-001", fmt="markdown"))
```

## Project layout

```
src/satellite_image_analytics/   20 modules (models, geo, raster, indices,
                                 classification, cloud, change_detection,
                                 statistics, time_series, catalog, alerts,
                                 validation, persistence, reporting,
                                 visualization, config, pipeline, api,
                                 cli, utils)
tests/                           unittest suite (50+ tests)
docs/                            architecture, usage, API, index reference
examples/demo.py                 end-to-end runnable example
data/sample_scene.json           small sample scene description
```

## Running tests

```bash
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Design notes

- Reflectance values are expected in `[0, 1]`; validators reject values
  outside a configurable tolerance rather than silently clipping science data.
- Every public function validates shapes before computing, so mismatched
  band grids fail loudly with `ValueError`.
- Deterministic sample scenes (no randomness) keep demos and tests stable.

## Author

Ammar Abdel Fattah (عمار عبد الفتاح) — AI Engineer

## License

MIT — see [LICENSE](LICENSE).


---

## 🖼️ Project Snapshot

![Satellite Image Analytics cover](https://capsule-render.vercel.app/api?type=waving&color=0:0f2027,50:203a43,100:2c5364&height=160&section=header&text=Satellite%20Image%20Analytics&fontSize=38&fontColor=ffffff&animation=fadeIn)

![Satellite Image Analytics repository card](https://github-readme-stats.vercel.app/api/pin/?username=marbdalftah72-spec&repo=satellite-image-analytics&theme=tokyonight&hide_border=true)

[🌐 Portfolio](https://marbdalftah72-spec.github.io/portfolio/) · [💼 LinkedIn](https://www.linkedin.com/in/ammar-abdelfttah-4279b0325/) · [🐙 GitHub Profile](https://github.com/marbdalftah72-spec)
