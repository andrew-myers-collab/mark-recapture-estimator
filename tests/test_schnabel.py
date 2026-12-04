import os
import unittest

from mark_recapture import checks, io, schnabel
from mark_recapture.io import Session

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "samples")


def rows(name="schnabel.csv"):
    return io.read_counts(os.path.join(SAMPLES, name))[0]


class SchnabelTests(unittest.TestCase):
    def test_marked_sequence(self):
        self.assertEqual(schnabel.marked_at_large(rows()), [0, 40, 79, 117, 145])

    def test_s_and_r(self):
        res = schnabel.estimate(rows())
        self.assertEqual(res["s"], 17624)
        self.assertEqual(res["r"], 52)

    def test_estimate_and_raw(self):
        res = schnabel.estimate(rows())
        self.assertAlmostEqual(res["schnabel"], 332.53, places=2)
        self.assertAlmostEqual(res["raw"], 338.92, places=2)

    def test_normal_ci(self):
        res = schnabel.estimate(rows())
        self.assertEqual(res["ci_method"], "normal")
        self.assertAlmostEqual(res["ci_low"], 262.52, places=2)
        self.assertAlmostEqual(res["ci_high"], 453.45, places=2)

    def test_poisson_ci(self):
        res = schnabel.estimate(rows("schnabel4.csv"))
        self.assertEqual(res["ci_method"], "poisson")
        self.assertEqual((res["s"], res["r"]), (10664, 32))
        self.assertAlmostEqual(res["schnabel"], 323.15, places=2)
        self.assertAlmostEqual(res["ci_low"], 230.95, places=2)
        self.assertAlmostEqual(res["ci_high"], 465.92, places=2)

    def test_removed_lowers_marked(self):
        kept = [Session("S1", 40, 0, 40), Session("S2", 45, 6, 45), Session("S3", 50, 12, 50)]
        gone = [Session("S1", 40, 0, 30), Session("S2", 45, 6, 45), Session("S3", 50, 12, 50)]
        self.assertEqual(schnabel.marked_at_large(kept)[1], 40)
        self.assertEqual(schnabel.marked_at_large(gone)[1], 30)

    def test_three_session_minimum(self):
        found = checks.check_rows(rows("schnabel.csv")[:2], 3)
        self.assertEqual([f.code for f in found], ["MRC003"])

    def test_trend_mrc010(self):
        up = [Session("S1", 50, 0, 50), Session("S2", 50, 10, 50),
              Session("S3", 50, 10, 50), Session("S4", 50, 5, 50)]
        self.assertEqual([f.code for f in checks.check_trend(up)], ["MRC010"])
        self.assertEqual(checks.check_trend(rows()), [])


if __name__ == "__main__":
    unittest.main()
