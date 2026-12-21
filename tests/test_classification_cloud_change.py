import unittest

from satellite_image_analytics.change_detection import (
    change_mask, change_summary, class_transitions, diff_grid, gain_loss)
from satellite_image_analytics.classification import (
    class_areas_km2, class_fractions, classify_grid, classify_pixel,
    classification_summary, dominant_class)
from satellite_image_analytics.cloud import (
    clear_sky_fraction, cloud_fraction, cloud_mask, cloud_summary,
    is_cloud_pixel, mask_clouds)
from satellite_image_analytics.indices import compute_all_indices
from satellite_image_analytics.models import make_sample_scene


class TestClassification(unittest.TestCase):
    def test_pixel_rules(self):
        self.assertEqual(classify_pixel(-0.3, 0.6, -0.3), "water")
        self.assertEqual(classify_pixel(0.7, -0.6, -0.5), "vegetation")
        self.assertEqual(classify_pixel(0.05, -0.1, 0.15), "built_up")
        self.assertEqual(classify_pixel(0.0, -0.2, -0.1), "bare_soil")
        self.assertEqual(classify_pixel(-0.01, 0.0, 0.0, brightness=0.9), "snow_ice")

    def test_sample_scene_classes(self):
        scene = make_sample_scene(size=8)
        grids = compute_all_indices(scene.bands)
        labels = classify_grid(grids["ndvi"], grids["ndwi"], grids["ndbi"],
                               scene.band("blue"))
        fractions = class_fractions(labels)
        self.assertAlmostEqual(sum(fractions.values()), 1.0)
        self.assertGreater(fractions["water"], 0.2)
        self.assertGreater(fractions["vegetation"], 0.4)
        self.assertEqual(dominant_class(labels), "vegetation")

    def test_areas_and_summary(self):
        labels = [["water", "vegetation"], ["vegetation", "vegetation"]]
        self.assertAlmostEqual(class_areas_km2(labels, 1000)["vegetation"], 3.0)
        summary = classification_summary(labels, 10)
        self.assertEqual(summary["pixel_count"], 4)
        with self.assertRaises(ValueError):
            class_fractions([])


class TestCloud(unittest.TestCase):
    def test_cloud_pixel(self):
        self.assertTrue(is_cloud_pixel(0.85, 0.86, 0.85, 0.84))
        self.assertFalse(is_cloud_pixel(0.04, 0.10, 0.06, 0.45))

    def test_sample_cloud_fraction(self):
        scene = make_sample_scene(size=8)
        frac = cloud_fraction(scene.band("blue"), scene.band("green"),
                              scene.band("red"), scene.band("nir"))
        self.assertAlmostEqual(frac, 4 / 64)
        summary = cloud_summary(scene.band("blue"), scene.band("green"),
                                scene.band("red"), scene.band("nir"))
        self.assertEqual(summary["cloud_pixels"], 4)
        self.assertAlmostEqual(summary["clear_sky_fraction"], 1 - 4 / 64)

    def test_mask_clouds(self):
        scene = make_sample_scene(size=8)
        mask = cloud_mask(scene.band("blue"), scene.band("green"),
                          scene.band("red"), scene.band("nir"))
        masked = mask_clouds(scene.band("nir"), mask, fill=-1)
        self.assertEqual(masked[0][0], -1)
        self.assertAlmostEqual(clear_sky_fraction(mask), 60 / 64)


class TestChange(unittest.TestCase):
    def test_diff_and_mask(self):
        before, after = [[0.2, 0.5]], [[0.5, 0.5]]
        self.assertAlmostEqual(diff_grid(before, after)[0][0], 0.3)
        self.assertEqual(change_mask(before, after, 0.1), [[True, False]])

    def test_gain_loss_and_summary(self):
        result = gain_loss([[0.5, 0.5, 0.5]], [[0.8, 0.2, 0.5]], 0.1)
        self.assertAlmostEqual(result["gain_fraction"], 1 / 3)
        self.assertAlmostEqual(result["loss_fraction"], 1 / 3)
        summary = change_summary([[0.5]], [[0.9]], 0.1)
        self.assertEqual(summary["changed_fraction"], 1.0)

    def test_class_transitions(self):
        transitions = class_transitions([["bare_soil", "water"]],
                                        [["vegetation", "water"]])
        self.assertEqual(transitions, {"bare_soil->vegetation": 1})
        with self.assertRaises(ValueError):
            class_transitions([["water"]], [["water", "water"]])


if __name__ == "__main__":
    unittest.main()
