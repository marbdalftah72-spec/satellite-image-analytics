# Usage

## CLI

```bash
PYTHONPATH=src python3 -m satellite_image_analytics.cli demo --size 12
PYTHONPATH=src python3 -m satellite_image_analytics.cli indices --red 0.08 --nir 0.45
PYTHONPATH=src python3 -m satellite_image_analytics.cli analyze --json
PYTHONPATH=src python3 -m satellite_image_analytics.cli search --sensor Sentinel-2 --max-cloud 20
PYTHONPATH=src python3 -m satellite_image_analytics.cli report --format html --out report.html
PYTHONPATH=src python3 -m satellite_image_analytics.cli health
```

## Building a scene by hand

```python
from satellite_image_analytics.models import BoundingBox, Scene

scene = Scene(
    scene_id="MY-001", sensor="Sentinel-2", acquired="2026-06-15",
    bbox=BoundingBox(31.0, 30.0, 31.1, 30.1),
    bands={
        "blue":  [[0.04, 0.10]],
        "green": [[0.10, 0.08]],
        "red":   [[0.06, 0.04]],
        "nir":   [[0.45, 0.02]],
        "swir1": [[0.14, 0.01]],
    },
    cloud_cover=5.0, resolution_m=10.0,
)
```

## Loading the bundled sample

```python
from pathlib import Path
from satellite_image_analytics.persistence import scene_from_json

scene = scene_from_json(Path("data/sample_scene.json").read_text())
```

## Configuration

`AnalyticsConfig` controls cloud/change thresholds, histogram bins, and the
report title; pass it to `SatelliteAnalyticsAPI(config=...)` or
`AnalysisPipeline(config)`. Unknown keys in `from_dict` raise `ValueError`.
