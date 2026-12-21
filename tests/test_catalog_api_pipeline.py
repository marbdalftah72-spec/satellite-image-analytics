import unittest

from satellite_image_analytics import SatelliteAnalyticsAPI, make_sample_scene
from satellite_image_analytics.alerts import AlertRule, default_rules, evaluate_rules
from satellite_image_analytics.catalog import Catalog
from satellite_image_analytics.config import AnalyticsConfig
from satellite_image_analytics.models import BoundingBox
from satellite_image_analytics.pipeline import AnalysisPipeline
from satellite_image_analytics.validation import validate_grid, validate_scene_dict


def demo_api():
    api = SatelliteAnalyticsAPI()
    api.ingest_scene(make_sample_scene("A", acquired="2026-06-15"))
    api.ingest_scene(make_sample_scene("B", acquired="2026-07-15",
                                       vegetation_shift=0.05))
    cloudy = make_sample_scene("C", sensor="Landsat-9", acquired="2026-07-20")
    cloudy.cloud_cover = 80.0
    api.ingest_scene(cloudy)
    return api


class TestCatalog(unittest.TestCase):
    def test_add_get_remove(self):
        catalog = Catalog()
        catalog.add(make_sample_scene("A"))
        self.assertIn("A", catalog)
        with self.assertRaises(ValueError):
            catalog.add(make_sample_scene("A"))
        catalog.add(make_sample_scene("A"), replace=True)
        self.assertEqual(catalog.remove("A").scene_id, "A")
        with self.assertRaises(KeyError):
            catalog.get("missing")

    def test_search_filters(self):
        api = demo_api()
        self.assertEqual(len(api.search_scenes(max_cloud=20)), 2)
        self.assertEqual(len(api.search_scenes(sensor="landsat-9")), 1)
        self.assertEqual(len(api.search_scenes(start="2026-07-01")), 2)
        self.assertEqual(len(api.search_scenes(
            bbox={"min_lon": 31.0, "min_lat": 30.0,
                  "max_lon": 31.05, "max_lat": 30.05})), 3)
        self.assertEqual(api.search_scenes(
            bbox={"min_lon": 40, "min_lat": 40, "max_lon": 41, "max_lat": 41}), [])

    def test_catalog_summary(self):
        summary = demo_api().catalog_summary()
        self.assertEqual(summary["scene_count"], 3)
        self.assertEqual(summary["earliest"], "2026-06-15")
        self.assertIn("Sentinel-2", summary["sensors"])


class TestPipelineApi(unittest.TestCase):
    def test_analyze_scene(self):
        result = demo_api().analyze_scene("A")
        self.assertIn("ndvi", result["indices"])
        self.assertTrue(result["classification"]["available"])
        self.assertNotIn("index_grids", result)
        self.assertGreater(result["metrics"]["ndvi_mean"], 0)

    def test_analyze_with_grids(self):
        result = demo_api().analyze_scene("A", include_grids=True)
        self.assertEqual(len(result["index_grids"]["ndvi"]), 8)
        self.assertIn("labels", result["classification"])

    def test_compare_scenes(self):
        comparison = demo_api().compare_scenes("A", "B")
        self.assertGreater(comparison["ndvi_change"]["diff_stats"]["mean"], 0)
        self.assertIn("class_transitions", comparison)

    def test_health_list_delete(self):
        api = demo_api()
        self.assertEqual(api.health()["status"], "ok")
        self.assertEqual(len(api.list_scenes()), 3)
        self.assertEqual(api.delete_scene("C"), {"deleted": "C"})
        self.assertEqual(len(api.list_scenes()), 2)

    def test_ndvi_time_series(self):
        series = demo_api().ndvi_time_series(["A", "B"])
        self.assertEqual(series["count"], 2)
        self.assertEqual(series["trend"]["direction"], "increasing")

    def test_ingest_dict_and_validation(self):
        api = SatelliteAnalyticsAPI()
        scene = make_sample_scene("D")
        api.ingest_scene(scene.to_dict())
        self.assertEqual(api.get_scene("D")["scene_id"], "D")
        with self.assertRaises(ValueError):
            api.ingest_scene({"scene_id": "bad"})

    def test_pipeline_direct(self):
        result = AnalysisPipeline().analyze(make_sample_scene())
        self.assertAlmostEqual(result["cloud"]["cloud_fraction"], 4 / 64)
        self.assertIsNotNone(result["ndvi_health"])


class TestAlertsConfigValidation(unittest.TestCase):
    def test_alert_rules(self):
        rule = AlertRule("cloud_percent", ">", 40, "warning", "cloudy")
        self.assertIsNotNone(rule.evaluate({"cloud_percent": 55}))
        self.assertIsNone(rule.evaluate({"cloud_percent": 10}))
        self.assertIsNone(rule.evaluate({}))
        with self.assertRaises(ValueError):
            AlertRule("x", "!=", 1)
        fired = evaluate_rules(default_rules(), {"cloud_percent": 90})
        self.assertEqual(len(fired), 1)

    def test_config_roundtrip_and_validation(self):
        config = AnalyticsConfig.from_dict({"histogram_bins": 5})
        self.assertEqual(config.to_dict()["histogram_bins"], 5)
        with self.assertRaises(ValueError):
            AnalyticsConfig.from_dict({"nope": 1})
        with self.assertRaises(ValueError):
            AnalyticsConfig(change_threshold=5)

    def test_validation_issues(self):
        self.assertEqual(validate_scene_dict(make_sample_scene().to_dict()), [])
        self.assertTrue(validate_scene_dict({"scene_id": "x"}))
        self.assertTrue(validate_grid([[1], [1, 2]]))
        self.assertEqual(validate_grid([[0.1, 0.2]]), [])


if __name__ == "__main__":
    unittest.main()
