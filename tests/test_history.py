import os
import unittest

from mark_recapture import history, io

SAMPLES = os.path.join(os.path.dirname(__file__), "..", "samples")


class HistoryTests(unittest.TestCase):
    def test_parse(self):
        animals, finds = history.parse([("A1", "01101", ""), ("A2", "10000", "")])
        self.assertEqual(finds, [])
        self.assertEqual(animals[0].history, "01101")
        self.assertIsNone(animals[0].removed)

    def test_wrong_length(self):
        _, finds = history.parse([("A1", "01101", ""), ("A2", "0110", "")])
        self.assertEqual([f.code for f in finds], ["MRC006"])

    def test_bad_character(self):
        _, finds = history.parse([("A1", "01201", "")])
        self.assertEqual([f.code for f in finds], ["MRC006"])

    def test_duplicate_id(self):
        _, finds = history.parse([("A1", "01101", ""), ("A1", "10000", "")])
        self.assertEqual([f.code for f in finds], ["MRC007"])

    def test_removal(self):
        animals, finds = history.parse([("A1", "11000", "2"), ("A2", "11100", "")])
        self.assertEqual(finds, [])
        rows = history.to_counts(animals)
        self.assertEqual(rows[1].caught, 2)
        self.assertEqual(rows[1].released, 1)  # A1 left in session 2
        self.assertEqual(rows[2].caught, 1)    # only A2 remains
        self.assertEqual(rows[2].recaptured, 1)

    def test_round_trip_to_counts(self):
        recs, _ = io.read_history(os.path.join(SAMPLES, "history.csv"))
        animals, finds = history.parse(recs)
        self.assertEqual(finds, [])
        expected, _ = io.read_counts(os.path.join(SAMPLES, "history_counts.csv"))
        self.assertEqual(history.to_counts(animals), expected)


if __name__ == "__main__":
    unittest.main()
