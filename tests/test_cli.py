import contextlib
import io as stdio
import json
import os
import tempfile
import unittest

from mark_recapture import cli, plan

ROOT = os.path.join(os.path.dirname(__file__), "..")
SAMPLES = os.path.join(ROOT, "samples")


def run(*argv):
    out, err = stdio.StringIO(), stdio.StringIO()
    with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
        code = cli.main(list(argv))
    return code, out.getvalue(), err.getvalue()


def sample(*parts):
    return os.path.join(SAMPLES, *parts)


class CliTests(unittest.TestCase):
    def test_plan_monotone(self):
        sizes = [c for _, c in plan.plan(1000, 200)]
        self.assertEqual(sizes, sorted(sizes))
        self.assertLess(sizes[0], sizes[-1])
        self.assertLessEqual(plan.half_width_ratio(1000, 200, sizes[0]), 0.25)

    def test_exit_0_on_samples(self):
        self.assertEqual(run("petersen", "--counts", sample("petersen.csv"))[0], 0)
        self.assertEqual(run("schnabel", "--counts", sample("schnabel.csv"))[0], 0)
        self.assertEqual(run("check", "--history", sample("history.csv"))[0], 0)
        self.assertEqual(run("plan", "--guess", "500", "--marked", "100")[0], 0)

    def test_demo_lines(self):
        _, out, _ = run("petersen", "--counts", sample("petersen.csv"))
        self.assertIn("Chapman N = 469.0  95% CI 321.4 .. 710.4 (poisson, R = 25)"
                      "  min known alive 195", out.splitlines())
        _, out, _ = run("schnabel", "--counts", sample("schnabel.csv"))
        self.assertIn("Schnabel N = 332.5  95% CI 262.5 .. 453.5 (normal, R = 52)",
                      out.splitlines())

    def test_exit_1_on_defects(self):
        code, out, _ = run("check", "--counts", sample("defects"))
        self.assertEqual(code, 1)
        for cid in ("MRC001", "MRC002", "MRC003", "MRC004", "MRC005", "MRC006",
                    "MRC007", "MRC008", "MRC009"):
            self.assertIn(cid, out)
        self.assertEqual(run("check", "--counts", sample("defects", "r_gt_c.csv"))[0], 1)
        self.assertEqual(run("petersen", "--counts", sample("defects", "r_gt_c.csv"))[0], 1)

    def test_exit_2_on_missing_file(self):
        self.assertEqual(run("petersen", "--counts", sample("nope.csv"))[0], 2)
        self.assertEqual(run("petersen")[0], 2)
        self.assertEqual(run("petersen", "--counts", sample("petersen.csv"),
                             "--second", "S9")[0], 2)

    def test_csv_header(self):
        _, out, _ = run("petersen", "--counts", sample("petersen.csv"), "--format", "csv")
        self.assertEqual(out.splitlines()[0],
                         "m,c,r,lincoln_petersen,chapman,variance,se,ci_low,ci_high,"
                         "ci_method,level,mka")

    def test_json_full_precision(self):
        _, out, _ = run("petersen", "--counts", sample("petersen.csv"), "--format", "json")
        data = json.loads(out)
        self.assertAlmostEqual(data["variance"], 4770.689513477975, places=9)
        self.assertNotEqual(data["chapman"], round(data["chapman"], 1))

    def test_out_file_and_history_input(self):
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, "o.json")
            code, out, _ = run("schnabel", "--history", sample("history.csv"),
                               "--format", "json", "--out", path)
            self.assertEqual((code, out), (0, ""))
            with open(path, encoding="utf-8") as f:
                self.assertEqual(len(json.load(f)["sessions"]), 5)

    def test_petersen_zero_recaptures_na(self):
        code, out, err = run("petersen", "--counts", sample("defects", "r_zero.csv"))
        self.assertEqual(code, 0)
        self.assertIn("Chapman N = n/a", out)
        self.assertIn("MRC004", err)


if __name__ == "__main__":
    unittest.main()
