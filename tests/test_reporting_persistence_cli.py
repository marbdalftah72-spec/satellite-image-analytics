import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path

from satellite_image_analytics import SatelliteAnalyticsAPI, make_sample_scene
from satellite_image_analytics.cli import main
from satellite_image_analytics.persistence import (
    load_catalog, save_catalog, scene_from_json, scene_to_json, stats_to_csv)
from satellite_image_analytics.reporting import html_report, markdown_report, text_summary
from satellite_image_analytics.visualization import (
    ascii_class_map, ascii_map, legend_text, svg_class_map, svg_heatmap)


def analyzed():
    api = SatelliteAnalyticsAPI()
    api.ingest_scene(make_sample_scene("RPT-1"))
    return api, api.pipeline.analyze(api.catalog.get("RPT-1"))


class TestReporting(unittest.TestCase):
    def test_markdown_report(self):
        _, result = analyzed()
        report = markdown_report(result)
        self.assertIn("# Satellite Image Analytics Report", report)
        self.assertIn("| NDVI |", report)
        self.assertIn("## Land cover", report)

    def test_html_and_text_reports(self):
        _, result = analyzed()
        self.assertIn("<table>", html_report(result))
        self.assertIn("RPT-1", text_summary(result))

    def test_export_formats(self):
        api, _ = analyzed()
        for fmt in ("markdown", "html", "text", "csv"):
            self.assertTrue(api.export_report("RPT-1", fmt=fmt))
        with self.assertRaises(ValueError):
            api.export_report("RPT-1", fmt="pdf")


class TestVisualization(unittest.TestCase):
    def test_ascii_maps(self):
        _, result = analyzed()
        self.assertEqual(len(ascii_map(result["index_grids"]["ndvi"]).splitlines()), 8)
        self.assertIn("V", ascii_class_map(result["classification"]["labels"]))
        self.assertIn("vegetation", legend_text())

    def test_svg_outputs(self):
        _, result = analyzed()
        svg = svg_heatmap(result["index_grids"]["ndvi"], "NDVI <test>")
        self.assertIn("<svg", svg)
        self.assertIn("&lt;test&gt;", svg)
        self.assertIn("<rect", svg_class_map(result["classification"]["labels"]))


class TestPersistence(unittest.TestCase):
    def test_scene_json_roundtrip(self):
        scene = make_sample_scene("JSON-1")
        clone = scene_from_json(scene_to_json(scene))
        self.assertEqual(clone.scene_id, "JSON-1")
        self.assertEqual(clone.bands, scene.bands)

    def test_catalog_save_load(self):
        api, _ = analyzed()
        with tempfile.TemporaryDirectory() as tmp:
            path = save_catalog(api.catalog, Path(tmp) / "catalog.json")
            loaded = load_catalog(path)
            self.assertEqual(len(loaded), 1)
            self.assertIn("RPT-1", loaded)

    def test_stats_csv(self):
        csv_text = stats_to_csv({"ndvi": {"mean": 0.5, "min": -0.2}})
        self.assertIn("index,mean,min", csv_text)
        self.assertIn("ndvi,0.5,-0.2", csv_text)
        with self.assertRaises(ValueError):
            stats_to_csv({})


class TestCli(unittest.TestCase):
    def run_cli(self, argv):
        buffer = io.StringIO()
        with redirect_stdout(buffer):
            code = main(argv)
        return code, buffer.getvalue()

    def test_demo_command(self):
        code, out = self.run_cli(["demo"])
        self.assertEqual(code, 0)
        self.assertIn("NDVI map", out)
        self.assertIn("Land cover", out)

    def test_indices_command(self):
        code, out = self.run_cli(["indices", "--red", "0.06", "--nir", "0.45"])
        self.assertEqual(code, 0)
        self.assertGreater(json.loads(out)["ndvi"], 0.7)

    def test_search_and_health_commands(self):
        code, out = self.run_cli(["search", "--max-cloud", "20"])
        self.assertEqual(code, 0)
        self.assertIn("2 scene(s) matched", out)
        code, out = self.run_cli(["health"])
        self.assertEqual(json.loads(out)["status"], "ok")

    def test_analyze_and_report_commands(self):
        code, out = self.run_cli(["analyze", "--json"])
        self.assertEqual(code, 0)
        self.assertIn("ndvi", json.loads(out)["indices"])
        code, out = self.run_cli(["report", "--format", "text"])
        self.assertIn("SAMPLE-2026-06", out)


if __name__ == "__main__":
    unittest.main()
