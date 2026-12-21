# Spectral index reference

All indices use surface reflectance in `[0, 1]` and return values clamped
to `[-1, 1]`.

| Index | Formula | Interpretation |
|---|---|---|
| NDVI | `(NIR − Red) / (NIR + Red)` | Vegetation vigour; >0.35 dense/healthy |
| NDWI | `(Green − NIR) / (Green + NIR)` | Open water; >0.25 likely water |
| NDBI | `(SWIR − NIR) / (SWIR + NIR)` | Built-up land; >0.05 likely urban |
| NDMI | `(NIR − SWIR) / (NIR + SWIR)` | Canopy moisture |
| EVI | `2.5·(NIR − Red) / (NIR + 6·Red − 7.5·Blue + 1)` | Vegetation, reduced atmosphere/soil effects |
| SAVI | `1.5·(NIR − Red) / (NIR + Red + 0.5)` | Vegetation over bright soils |

## Classification rules (in order)

1. Bright (`>0.75`) + low NDVI/NDWI → `snow_ice`
2. NDWI > 0.25 and NDVI < 0.1 → `water`
3. NDVI ≥ 0.35 → `vegetation`
4. NDBI > 0.05 and NDVI < 0.3 → `built_up`
5. NDVI ≥ 0.12 → `vegetation`
6. NDVI ≥ −0.05 → `bare_soil`, otherwise `unknown`

Cloud pixels are bright (mean visible ≥ 0.55), spectrally flat
(max−min visible ≤ 0.12), with NIR ≥ 0.4.
