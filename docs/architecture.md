# Architecture

## Layers

1. **Domain** (`models`, `geo`, `config`) — validated scene/bounding-box
   dataclasses, geodesy, thresholds. No I/O.
2. **Computation** (`raster`, `indices`, `classification`, `cloud`,
   `change_detection`, `statistics`, `time_series`) — pure functions over
   `list[list[float]]` grids. Every function validates shapes first.
3. **Services** (`catalog`, `alerts`, `pipeline`, `validation`) — stateful
   catalog, alert rules, and the orchestrating analysis pipeline.
4. **Interfaces** (`api`, `cli`, `reporting`, `visualization`,
   `persistence`) — API-like service object, argparse CLI, Markdown/HTML/text
   reports, ASCII/SVG rendering, JSON/CSV storage.

## Data flow

```
Scene (bands) ─► compute_all_indices ─► index grids + stats
              ─► cloud_summary        ─► cloud fraction
              ─► classify_grid        ─► labels, fractions, areas
              ─► metrics ─► alert rules ─► alerts
              ─► reporting / visualization / persistence
```

## Invariants

- All bands in a scene share one rectangular shape (enforced at construction).
- Reflectance outside `[-0.5, 1.5]` is rejected, not clipped.
- Index outputs are clamped to `[-1, 1]`.
- Sample scenes are deterministic; tests never depend on randomness or time.

## Extending

- Real raster I/O: add a reader that produces band grids and a `Scene`;
  nothing downstream changes.
- HTTP deployment: wrap `SatelliteAnalyticsAPI` methods in any framework;
  they already return JSON-serialisable dictionaries.
- New indices: add a scalar + grid pair in `indices.py` and register it in
  `compute_all_indices`.
