import unittest

from mark_recapture import checks, history, io
from mark_recapture.io import Session
import os
import tempfile


def codes(findings):
    return [f.code for f in findings]


class CheckTests(unittest.TestCase):
    def test_mrc001(self):
        rows = [Session("S1", 50, 0, 50), Session("S2", 40, 45, 40)]
        self.assertIn("MRC001", codes(checks.check_rows(rows)))
        rows = [Session("S1", 50, 0, 50), Session("S2", 90, 60, 90)]  # R > M
        self.assertIn("MRC001", codes(checks.check_rows(rows)))

    def test_mrc002(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "bad.csv")
            with open(path, "w", newline="\n") as f:
                f.write("session,caught,recaptured\nS1,10,0\nS2,x,1\nS3,5.5,1\n")
            rows, finds = io.read_counts(path)
            self.assertEqual(rows, [])
            self.assertEqual(codes(finds), ["MRC002", "MRC002"])
            with open(path, "w", newline="\n") as f:
                f.write("session,caught\nS1,10\n")
            self.assertEqual(codes(io.read_counts(path)[1]), ["MRC002"])

    def test_mrc004(self):
        self.assertEqual(codes(checks.check_recaptures(0)), ["MRC004"])

    def test_mrc005(self):
        self.assertEqual(codes(checks.check_recaptures(4)), ["MRC005"])
        self.assertEqual(checks.check_recaptures(7), [])

    def test_mrc008(self):
        _, finds = history.parse([("A1", "01101", "2")])
        self.assertEqual(codes(finds), ["MRC008"])

    def test_mrc009(self):
        rows = [Session("S1", 50, 0, 60), Session("S2", 40, 10, 40)]
        found = checks.check_rows(rows)
        self.assertEqual(codes(found), ["MRC009"])
        self.assertEqual(found[0].severity, "warning")


if __name__ == "__main__":
    unittest.main()
