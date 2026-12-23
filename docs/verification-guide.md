# Analyst verification guide

This additive guide complements the README and the existing docs folder.
It changes no source module and no sample data.

## Five-minute verification

Run these from the repository root (the folder that contains `src/`):

```bash
PYTHONPATH=src python3 -m satellite_image_analytics.cli demo
PYTHONPATH=src python3 -m satellite_image_analytics.cli indices --red 0.08 --nir 0.45 --green 0.12 --swir 0.20 --blue 0.05
PYTHONPATH=src python3 -m satellite_image_analytics.cli analyze
PYTHONPATH=src python3 -m satellite_image_analytics.cli search --max-cloud 20
PYTHONPATH=src python3 -m unittest discover -s tests -v
```

## Interpreting outputs

- Indices: NDVI, NDWI, NDBI, EVI, SAVI and NDMI are computed scalar and
  per-grid; reflectance inputs are expected in [0, 1] and validators
  reject out-of-tolerance values instead of silently clipping them.
- Classification fractions (water, vegetation, built-up, bare soil,
  snow/ice, unknown) are area fractions of the scene grid.
- Change detection reports gain/loss summaries and before/after
  classification transitions; mismatched band shapes fail loudly with
  ValueError by design.

## Logo

![Satellite Image Analytics logo](assets/logo.svg)

Author: Ammar Abdel Fattah - AI Engineer.
