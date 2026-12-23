"""Unit checks plus reproducibility checks for the archived aggregate release."""
import csv
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT))
import run_order as analysis


def sample(shot, lag, estimate, spline, player="P01"):
    predicted = dict.fromkeys(analysis.METHODS, estimate)
    predicted["Spline"] = spline
    return analysis.Mask(60, player, shot, -100, 4, lag, predicted)


class OrderTests(unittest.TestCase):
    def test_quantization_and_ties(self):
        self.assertEqual(analysis.on_grid(-16.66666667, 60), -1)
        self.assertEqual(analysis.on_grid(33.33333333, 30), 1)
        with self.assertRaises(ValueError):
            analysis.on_grid(17, 60)
        self.assertEqual([analysis.order(i, 1) for i in range(-2, 3)], [-1, 0, 0, 0, 1])

    def test_player_weighting_and_reversals(self):
        rows = [sample(1, 1, -2, 1), sample(2, 0, 1, 0), sample(3, -2, -2, -2, "P02")]
        report = analysis.scores(rows, 0, "Paired")
        self.assertEqual(report["shifts_ge50ms"], 1)
        self.assertEqual(report["reversals"], 1)
        self.assertEqual(report["tie_changes"], 1)
        self.assertAlmostEqual(report["pooled_change_rate"], 2/3)
        self.assertEqual(report["macro_change_rate"], .5)

    def test_disagreements_are_not_all_changes(self):
        # Both methods can change the original class and still disagree.
        rows = [sample(1, 0, 1, -1), sample(2, 1, 1, -1), sample(3, 0, 1, 0)]
        result = analysis.paired_comparison(rows, 0)
        self.assertEqual(result["both_changed"], 1)
        self.assertEqual(result["different_predictions"], 3)
        empty = analysis.screening(rows, 0, analysis.GATES["two"])
        self.assertEqual(empty["pooled_risk"], "")
        self.assertEqual(empty["macro_risk"], "")

    def test_unanimity_is_blind_to_reference(self):
        gate = analysis.GATES["four"]
        a = analysis.screening([sample(1, 0, 1, 1)], 0, gate)
        b = analysis.screening([sample(1, 1, 1, 1)], 0, gate)
        self.assertEqual((a["retained"], b["retained"]), (1, 1))
        self.assertEqual((a["retained_changes"], b["retained_changes"]), (1, 0))

    def test_incomplete_and_duplicate_methods(self):
        header = ("threshold,hz,player,row_id,offset,frames,method,ref_lag_ms,peak_delta_ms,"
                  "timing_ms,shift50,duration,trial,anchor\n")
        row = "0.32,60,P01,1,-100,4,Spline,0,0,0,0,66.66666667,T01,110\n"
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "input.csv"
            path.write_text(header+row, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Incomplete"):
                analysis.read_masks(path)
            path.write_text(header+row+row, encoding="utf-8")
            with self.assertRaisesRegex(ValueError, "Duplicate"):
                analysis.read_masks(path)

    def test_archived_paired_counts(self):
        with (ROOT / "order_paired.csv").open(encoding="utf-8") as f:
            all_rows = [r for r in csv.DictReader(f) if r["stratum"] == "overall"]
        self.assertEqual(len(all_rows), 6)
        for r in all_rows:
            n = sum(int(r[c]) for c in ("both_match", "both_changed",
                                       "spline_only_changed", "paired_only_changed"))
            self.assertEqual(n, int(r["masks"]))
            self.assertEqual(n, 9 * int(r["throws"]))
            if r["hz"] == "60" and r["tolerance_frames"] == "0":
                self.assertEqual((n, int(r["both_changed"])), (4113, 68))
                self.assertEqual((int(r["spline_only_changed"]), int(r["paired_only_changed"])),
                                 (28, 28))


if __name__ == "__main__":
    unittest.main()
