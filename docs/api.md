# API reference

`SatelliteAnalyticsAPI` mirrors a REST resource model. All methods return
plain dictionaries/lists/strings suitable for JSON serialisation.

| Method | REST analogue | Notes |
|---|---|---|
| `health()` | `GET /health` | status, version, scene count |
| `ingest_scene(scene_or_dict, replace=False)` | `POST /scenes` | validates dict input |
| `list_scenes()` | `GET /scenes` | summaries, date order |
| `get_scene(id)` | `GET /scenes/{id}` | `KeyError` if absent |
| `delete_scene(id)` | `DELETE /scenes/{id}` | returns deleted id |
| `search_scenes(sensor, start, end, max_cloud, bbox)` | `GET /scenes?filter…` | all filters optional |
| `catalog_summary()` | `GET /catalog/summary` | counts, sensors, date range |
| `analyze_scene(id, include_grids=False)` | `GET /scenes/{id}/analysis` | indices, cloud, classes, alerts |
| `compare_scenes(before, after)` | `POST /compare` | NDVI change + class transitions |
| `ndvi_time_series(ids=None)` | `GET /timeseries/ndvi` | trend, monthly means, anomalies |
| `export_report(id, fmt)` | `GET /scenes/{id}/report?fmt=` | markdown / html / text / csv |

Errors: `ValueError` for invalid input, `KeyError` for unknown scene ids.
