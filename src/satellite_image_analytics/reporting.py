"""Markdown / HTML / plain-text analysis reports."""
from __future__ import annotations

import html
from typing import Any

from .visualization import ascii_class_map, ascii_map, legend_text


def _fmt(value: Any) -> str:
    return f"{value:.4f}" if isinstance(value, float) else str(value)


def text_summary(result: dict[str, Any]) -> str:
    scene = result["scene"]
    lines = [
        f"Scene {scene['scene_id']} ({scene['sensor']}, {scene['acquired']})",
        f"Shape {scene['shape']}  cloud cover {scene['cloud_cover']}%  "
        f"area {scene['area_km2']} km2",
    ]
    for name, stats in sorted(result["indices"].items()):
        lines.append(f"{name.upper():5s} mean={stats['mean']:.4f} "
                     f"min={stats['min']:.4f} max={stats['max']:.4f}")
    if result["classification"].get("available"):
        lines.append(f"Dominant land cover: {result['classification']['dominant']}")
    for alert in result["alerts"]:
        lines.append(f"ALERT [{alert['severity']}] {alert['message']}")
    return "\n".join(lines)


def markdown_report(result: dict[str, Any], title: str = "Satellite Image Analytics Report") -> str:
    scene = result["scene"]
    lines = [f"# {title}", "",
             f"## Scene `{scene['scene_id']}`", "",
             f"- Sensor: {scene['sensor']}",
             f"- Acquired: {scene['acquired']}",
             f"- Shape: {scene['shape'][0]} x {scene['shape'][1]} pixels",
             f"- Resolution: {scene['resolution_m']} m",
             f"- Area: {scene['area_km2']} km2",
             f"- Catalogue cloud cover: {scene['cloud_cover']}%",
             "", "## Spectral indices", "",
             "| Index | Mean | Median | Min | Max | Std |",
             "|---|---|---|---|---|---|"]
    for name, stats in sorted(result["indices"].items()):
        lines.append(f"| {name.upper()} | {stats['mean']:.4f} | {stats['median']:.4f} "
                     f"| {stats['min']:.4f} | {stats['max']:.4f} | {stats['stdev']:.4f} |")
    if result.get("ndvi_health"):
        lines += ["", f"Vegetation health (mean NDVI): **{result['ndvi_health']}**"]
    if result["cloud"].get("available"):
        lines += ["", "## Cloud", "",
                  f"- Detected cloud: {result['cloud']['cloud_percent']:.2f}% "
                  f"({result['cloud']['cloud_pixels']}/{result['cloud']['total_pixels']} px)"]
    if result["classification"].get("available"):
        cls = result["classification"]
        lines += ["", "## Land cover", "", "| Class | Fraction | Area (km2) |",
                  "|---|---|---|"]
        for label, frac in sorted(cls["fractions"].items(), key=lambda kv: -kv[1]):
            lines.append(f"| {label} | {frac:.3f} | {cls['areas_km2'][label]:.6f} |")
        lines += ["", "```", ascii_class_map(cls["labels"]), "```", "", "```",
                  legend_text(), "```"]
    if "ndvi" in result.get("index_grids", {}):
        lines += ["", "## NDVI map", "", "```",
                  ascii_map(result["index_grids"]["ndvi"]), "```"]
    lines += ["", "## Alerts", ""]
    if result["alerts"]:
        lines += [f"- **{a['severity']}**: {a['message']}" for a in result["alerts"]]
    else:
        lines.append("- None")
    return "\n".join(lines) + "\n"


def html_report(result: dict[str, Any], title: str = "Satellite Image Analytics Report") -> str:
    scene = result["scene"]
    rows = "".join(
        f"<tr><td>{html.escape(name.upper())}</td><td>{s['mean']:.4f}</td>"
        f"<td>{s['min']:.4f}</td><td>{s['max']:.4f}</td></tr>"
        for name, s in sorted(result["indices"].items()))
    alerts = "".join(f"<li><strong>{html.escape(a['severity'])}</strong>: "
                     f"{html.escape(a['message'])}</li>" for a in result["alerts"]) or "<li>None</li>"
    return (
        "<!DOCTYPE html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
        f"<title>{html.escape(title)}</title>"
        "<style>body{font-family:sans-serif;margin:2rem}table{border-collapse:collapse}"
        "td,th{border:1px solid #ccc;padding:4px 10px}</style></head><body>"
        f"<h1>{html.escape(title)}</h1>"
        f"<p>Scene <code>{html.escape(scene['scene_id'])}</code> — "
        f"{html.escape(scene['sensor'])}, {html.escape(scene['acquired'])}</p>"
        "<table><tr><th>Index</th><th>Mean</th><th>Min</th><th>Max</th></tr>"
        f"{rows}</table><h2>Alerts</h2><ul>{alerts}</ul></body></html>\n"
    )
