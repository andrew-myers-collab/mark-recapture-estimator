import math
import unittest

from mark_recapture import poisson


class PoissonTests(unittest.TestCase):
    def test_zero_lower_is_zero(self):
        lo, hi = poisson.limits(0)
        self.assertEqual(lo, 0.0)
        self.assertAlmostEqual(hi, 3.6889, places=4)

    def test_r25(self):
        lo, hi = poisson.limits(25)
        self.assertAlmostEqual(lo, 16.1787, places=4)
        self.assertAlmostEqual(hi, 36.9049, places=4)

    def test_r32(self):
        lo, hi = poisson.limits(32)
        self.assertAlmostEqual(lo, 21.8880, places=4)
        self.assertAlmostEqual(hi, 45.1745, places=4)

    def test_level_90(self):
        lo, hi = poisson.limits(10, 0.90)
        self.assertAlmostEqual(lo, 5.4254, places=3)
        self.assertAlmostEqual(hi, 16.9622, places=3)

    def test_monotone_in_r(self):
        prev = poisson.limits(0)
        for r in range(1, 40):
            cur = poisson.limits(r)
            self.assertGreater(cur[0], prev[0])
            self.assertGreater(cur[1], prev[1])
            prev = cur

    def test_large_r_no_overflow(self):
        lo, hi = poisson.limits(5000)
        self.assertTrue(math.isfinite(lo) and math.isfinite(hi))
        self.assertLess(lo, 5000)
        self.assertGreater(hi, 5000)

    def test_bisection_tolerance(self):
        lo, hi = poisson.limits(25)
        self.assertAlmostEqual(1 - poisson.cdf(24, lo), 0.025, places=7)
        self.assertAlmostEqual(poisson.cdf(25, hi), 0.025, places=7)

    def test_bad_input(self):
        with self.assertRaises(ValueError):
            poisson.limits(-1)
        with self.assertRaises(ValueError):
            poisson.limits(5, 1.5)


if __name__ == "__main__":
    unittest.main()
