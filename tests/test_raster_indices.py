import unittest

from satellite_image_analytics import indices as idx
from satellite_image_analytics import raster


class TestIndices(unittest.TestCase):
    def test_ndvi_vegetation_and_water(self):
        self.assertGreater(idx.ndvi(0.06, 0.45), 0.7)
        self.assertLess(idx.ndvi(0.04, 0.02), 0)

    def test_ndwi_water(self):
        self.assertGreater(idx.ndwi(0.08, 0.02), 0.5)

    def test_ndbi_built_up(self):
        self.assertGreater(idx.ndbi(0.28, 0.22), 0)

    def test_ndmi_and_savi_evi(self):
        self.assertGreater(idx.ndmi(0.45, 0.14), 0)
        self.assertGreater(idx.savi(0.06, 0.45), 0.4)
        self.assertGreater(idx.evi(0.04, 0.06, 0.45), 0.3)
        with self.assertRaises(ValueError):
            idx.savi(0.1, 0.2, soil_factor=2)

    def test_zero_denominator_safe(self):
        self.assertEqual(idx.ndvi(0.0, 0.0), 0.0)

    def test_grid_indices(self):
        red, nir = [[0.06, 0.04]], [[0.45, 0.02]]
        grid = idx.ndvi_grid(red, nir)
        self.assertGreater(grid[0][0], 0.7)
        self.assertLess(grid[0][1], 0)
        with self.assertRaises(ValueError):
            idx.ndvi_grid([[0.1]], [[0.1, 0.2]])

    def test_compute_all(self):
        bands = {name: [[0.1, 0.2], [0.3, 0.4]]
                 for name in ("blue", "green", "red", "nir", "swir1")}
        out = idx.compute_all_indices(bands)
        self.assertEqual(set(out), {"ndvi", "savi", "ndwi", "ndbi", "ndmi", "evi"})
        with self.assertRaises(ValueError):
            idx.compute_all_indices({"blue": [[0.1]]})

    def test_vegetation_health(self):
        self.assertEqual(idx.vegetation_health(-0.1), "water-or-barren")
        self.assertEqual(idx.vegetation_health(0.5), "healthy")
        self.assertEqual(idx.vegetation_health(0.8), "dense")


class TestRaster(unittest.TestCase):
    def setUp(self):
        self.a = [[1.0, 2.0], [3.0, 4.0]]
        self.b = [[0.5, 0.5], [1.0, 1.0]]

    def test_arithmetic(self):
        self.assertEqual(raster.add(self.a, self.b), [[1.5, 2.5], [4.0, 5.0]])
        self.assertEqual(raster.subtract(self.a, self.b)[0][0], 0.5)
        self.assertEqual(raster.scale(self.a, 2)[1][1], 8.0)
        self.assertEqual(raster.offset(self.a, 1)[0][0], 2.0)

    def test_clip_and_normalize(self):
        self.assertEqual(raster.clip(self.a, 1.5, 3.5), [[1.5, 2.0], [3.0, 3.5]])
        norm = raster.normalize(self.a)
        self.assertEqual(norm[0][0], 0.0)
        self.assertEqual(norm[1][1], 1.0)
        self.assertEqual(raster.normalize([[2.0, 2.0]]), [[0.0, 0.0]])

    def test_masks(self):
        mask = raster.threshold_mask(self.a, 3.0)
        self.assertEqual(raster.mask_fraction(mask), 0.5)
        self.assertEqual(raster.apply_mask(self.a, mask, fill=-1)[1][0], -1)

    def test_crop_flip_rotate(self):
        self.assertEqual(raster.crop(self.a, 0, 1, 2, 1), [[2.0], [4.0]])
        self.assertEqual(raster.flip_horizontal(self.a)[0], [2.0, 1.0])
        self.assertEqual(raster.flip_vertical(self.a)[0], [3.0, 4.0])
        self.assertEqual(raster.rotate90(self.a), [[3.0, 1.0], [4.0, 2.0]])
        with self.assertRaises(ValueError):
            raster.crop(self.a, 0, 0, 3, 1)

    def test_resample_and_block_mean(self):
        self.assertEqual(len(raster.resample_nearest(self.a, 4, 4)), 4)
        self.assertEqual(raster.block_mean(self.a, 2), [[2.5]])
        with self.assertRaises(ValueError):
            raster.block_mean(self.a, 3)

    def test_gradient(self):
        grad = raster.gradient_magnitude([[0.0, 0.0], [0.0, 1.0]])
        self.assertGreater(grad[1][1], 0)


if __name__ == "__main__":
    unittest.main()
