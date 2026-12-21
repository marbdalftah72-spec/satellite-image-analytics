import unittest

from satellite_image_analytics.statistics import (
    correlation, grid_stats, histogram, mean, median, percentile, stdev,
    variance, zscores)
from satellite_image_analytics.time_series import (
    anomalies, linear_trend, monthly_aggregate, moving_average,
    peaks_and_troughs, series_summary)
from satellite_image_analytics.utils import chunked, clamp, format_bytes, slugify


class TestStatistics(unittest.TestCase):
    def test_central_tendency(self):
        self.assertEqual(mean([1, 2, 3]), 2.0)
        self.assertEqual(median([3, 1, 2]), 2)
        self.assertEqual(median([1, 2, 3, 4]), 2.5)
        self.assertEqual(mean([[1, 2], [3, 4]]), 2.5)

    def test_variance_stdev(self):
        self.assertAlmostEqual(variance([2, 4, 4, 4, 5, 5, 7, 9]), 4.0)
        self.assertAlmostEqual(stdev([2, 4, 4, 4, 5, 5, 7, 9]), 2.0)
        with self.assertRaises(ValueError):
            variance([1], sample=True)

    def test_percentile_and_histogram(self):
        self.assertEqual(percentile([0, 10], 50), 5.0)
        self.assertEqual(percentile([5], 90), 5)
        hist = histogram([0.0, 0.5, 1.0], bins=2)
        self.assertEqual(sum(h["count"] for h in hist), 3)
        self.assertEqual(histogram([2, 2])[0]["count"], 2)
        with self.assertRaises(ValueError):
            percentile([1], 101)

    def test_correlation_and_zscores(self):
        self.assertAlmostEqual(correlation([1, 2, 3], [2, 4, 6]), 1.0)
        self.assertAlmostEqual(correlation([1, 2, 3], [6, 4, 2]), -1.0)
        self.assertEqual(zscores([3, 3, 3]), [0.0, 0.0, 0.0])

    def test_grid_stats(self):
        stats = grid_stats([[0.0, 1.0], [0.5, 0.5]])
        self.assertEqual(stats["count"], 4)
        self.assertEqual(stats["mean"], 0.5)
        self.assertEqual(stats["max"], 1.0)


class TestTimeSeries(unittest.TestCase):
    def test_moving_average(self):
        self.assertEqual(moving_average([1, 2, 3, 4], 2), [1.5, 2.5, 3.5])
        with self.assertRaises(ValueError):
            moving_average([1], 5)

    def test_linear_trend(self):
        trend = linear_trend([1, 2, 3, 4])
        self.assertAlmostEqual(trend["slope"], 1.0)
        self.assertEqual(trend["direction"], "increasing")
        self.assertEqual(linear_trend([4, 3, 2])["direction"], "decreasing")

    def test_anomalies(self):
        values = [1.0] * 20 + [10.0]
        self.assertIn(20, anomalies(values, 2.0))

    def test_monthly_and_summary(self):
        dated = [("2026-01-05", 0.4), ("2026-01-20", 0.6), ("2026-02-01", 0.8)]
        self.assertAlmostEqual(monthly_aggregate(dated)["2026-01"], 0.5)
        summary = series_summary(dated)
        self.assertEqual(summary["count"], 3)
        self.assertEqual(summary["start"], "2026-01-05")

    def test_peaks_troughs(self):
        result = peaks_and_troughs([1, 3, 2, 4, 1])
        self.assertEqual(result["peaks"], [1, 3])
        self.assertEqual(result["troughs"], [2])


class TestUtils(unittest.TestCase):
    def test_helpers(self):
        self.assertEqual(clamp(5, 0, 1), 1)
        self.assertEqual(list(chunked([1, 2, 3], 2)), [[1, 2], [3]])
        self.assertEqual(slugify("Hello World!"), "hello-world")
        self.assertEqual(format_bytes(2048), "2.0 KB")
        self.assertEqual(format_bytes(10), "10 B")


if __name__ == "__main__":
    unittest.main()
