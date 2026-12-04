import unittest

from mark_recapture import checks, petersen


class PetersenTests(unittest.TestCase):
    def setUp(self):
        self.res = petersen.estimate(120, 100, 25)

    def test_lp_and_chapman(self):
        self.assertAlmostEqual(self.res["lincoln_petersen"], 480.0)
        self.assertAlmostEqual(self.res["chapman"], 469.04, places=2)

    def test_variance_and_se(self):
        self.assertAlmostEqual(self.res["variance"], 4770.69, places=2)
        self.assertAlmostEqual(self.res["se"], 69.07, places=2)

    def test_poisson_ci(self):
        self.assertEqual(self.res["ci_method"], "poisson")
        self.assertAlmostEqual(self.res["ci_low"], 321.41, places=2)
        self.assertAlmostEqual(self.res["ci_high"], 710.40, places=2)

    def test_normal_ci(self):
        res = petersen.estimate(120, 100, 25, "normal")
        self.assertAlmostEqual(res["ci_low"], 333.66, places=2)
        self.assertAlmostEqual(res["ci_high"], 604.42, places=2)

    def test_auto_switch(self):
        self.assertEqual(petersen.estimate(300, 200, 49)["ci_method"], "poisson")
        self.assertEqual(petersen.estimate(300, 200, 50)["ci_method"], "normal")

    def test_r_zero_is_na(self):
        res = petersen.estimate(120, 100, 0)
        for key in ("lincoln_petersen", "chapman", "ci_low", "ci_high"):
            self.assertIsNone(res[key])
        self.assertEqual(checks.check_recaptures(0)[0].code, "MRC004")

    def test_mka(self):
        self.assertEqual(self.res["mka"], 195)

    def test_mka_clamp(self):
        res = petersen.estimate(100, 100, 90, "normal")  # low limit falls below 110
        self.assertTrue(res["clamped"])
        self.assertEqual(res["ci_low"], 110)

    def test_r_equals_c_equals_m(self):
        res = petersen.estimate(50, 50, 50)
        self.assertAlmostEqual(res["chapman"], 50.0)
        self.assertAlmostEqual(res["variance"], 0.0)
        self.assertEqual(res["mka"], 50)


if __name__ == "__main__":
    unittest.main()
