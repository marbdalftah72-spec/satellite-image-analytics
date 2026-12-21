import math
import unittest

from satellite_image_analytics.geo import (
    bbox_area_km2, bbox_diagonal_km, expand_bbox, ground_resolution_m,
    haversine_km, tile_bounds, tile_for_latlon)
from satellite_image_analytics.models import BoundingBox, Scene, make_sample_scene


class TestBoundingBox(unittest.TestCase):
    def setUp(self):
        self.box = BoundingBox(31.0, 30.0, 31.1, 30.1)

    def test_center_and_size(self):
        self.assertAlmostEqual(self.box.center[0], 31.05)
        self.assertAlmostEqual(self.box.width_deg, 0.1)

    def test_contains(self):
        self.assertTrue(self.box.contains(31.05, 30.05))
        self.assertFalse(self.box.contains(32.0, 30.05))

    def test_intersects_and_intersection(self):
        other = BoundingBox(31.05, 30.05, 31.2, 30.2)
        self.assertTrue(self.box.intersects(other))
        inter = self.box.intersection(other)
        self.assertAlmostEqual(inter.min_lon, 31.05)
        self.assertIsNone(self.box.intersection(BoundingBox(40, 40, 41, 41)))

    def test_invalid_boxes(self):
        with self.assertRaises(ValueError):
            BoundingBox(31.1, 30.0, 31.0, 30.1)
        with self.assertRaises(ValueError):
            BoundingBox(-181, 0, 0, 1)
        with self.assertRaises(ValueError):
            BoundingBox(0, -91, 1, 0)

    def test_dict_roundtrip(self):
        self.assertEqual(BoundingBox.from_dict(self.box.to_dict()), self.box)


class TestGeo(unittest.TestCase):
    def test_haversine_zero_and_known(self):
        self.assertEqual(haversine_km(30, 31, 30, 31), 0.0)
        # One degree of latitude is about 111.19 km.
        self.assertAlmostEqual(haversine_km(30, 31, 31, 31), 111.19, delta=0.5)

    def test_haversine_invalid(self):
        with self.assertRaises(ValueError):
            haversine_km(91, 0, 0, 0)

    def test_bbox_area_and_diagonal(self):
        box = BoundingBox(31.0, 30.0, 31.1, 30.1)
        self.assertGreater(bbox_area_km2(box), 50)
        self.assertGreater(bbox_diagonal_km(box), 10)

    def test_expand_bbox(self):
        box = expand_bbox(BoundingBox(31.0, 30.0, 31.1, 30.1), 0.1)
        self.assertAlmostEqual(box.min_lon, 30.9)
        with self.assertRaises(ValueError):
            expand_bbox(box, -1)

    def test_tiles(self):
        x, y, z = tile_for_latlon(30.05, 31.05, 10)
        bounds = tile_bounds(x, y, z)
        self.assertTrue(bounds.contains(31.05, 30.05))
        with self.assertRaises(ValueError):
            tile_for_latlon(89, 0, 10)
        with self.assertRaises(ValueError):
            tile_bounds(9999, 0, 4)

    def test_ground_resolution_halves(self):
        self.assertAlmostEqual(ground_resolution_m(0, 10),
                               2 * ground_resolution_m(0, 11))


class TestScene(unittest.TestCase):
    def test_sample_scene(self):
        scene = make_sample_scene(size=8)
        self.assertEqual(scene.shape, (8, 8))
        self.assertEqual(scene.pixel_count, 64)
        self.assertTrue(scene.has_bands("red", "nir"))
        self.assertAlmostEqual(scene.area_km2, 64 * 0.0001)

    def test_scene_validation(self):
        with self.assertRaises(ValueError):
            make_sample_scene(size=1)
        scene = make_sample_scene()
        with self.assertRaises(KeyError):
            scene.band("thermal")
        with self.assertRaises(ValueError):
            Scene("X", "S", "not-a-date", scene.bbox, scene.bands)
        with self.assertRaises(ValueError):
            Scene("X", "S", "2026-01-01", scene.bbox, {"bogus": [[0.1]]})
        with self.assertRaises(ValueError):
            Scene("X", "S", "2026-01-01", scene.bbox,
                  {"red": [[0.1, 0.2]], "nir": [[0.1]]})

    def test_scene_dict_roundtrip(self):
        scene = make_sample_scene()
        clone = Scene.from_dict(scene.to_dict())
        self.assertEqual(clone.scene_id, scene.scene_id)
        self.assertEqual(clone.bands, scene.bands)
        self.assertIn("bands", scene.summary())


if __name__ == "__main__":
    unittest.main()
