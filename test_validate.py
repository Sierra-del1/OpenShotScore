"""Synthetic unit tests only. No observational data are included."""
import csv
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

if __package__:
    from . import validate as v
else:
    import validate as v


class ExpertTests(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=Path(__file__).parent)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)
        self.shots = {"s1": "p1", "s2": "p1", "s3": "p2", "s4": "p3", "s5": "p4"}
        self.panel = ["r1", "r2"]
        self.rows = [[shot, rater, *([index] * 6), ""]
                     for index, shot in enumerate(self.shots, 1) for rater in self.panel]
        self.rows[-1][-2:] = ["NA", "follow is occluded"]

    def csv(self, name, header, rows):
        path = self.folder / name
        with path.open("w", encoding="utf-8-sig", newline="") as stream:
            writer = csv.writer(stream)
            writer.writerow(header)
            writer.writerows(rows)
        return path

    def ratings(self, rows):
        return [self.csv("scores.csv", v.FORM, rows)]

    def model(self, rows):
        return self.csv("model.csv", ["shot_id", "model_score"], rows)

    def test_blinded_blank(self):
        out = self.folder / "forms"
        v.prepare(self.shots, self.panel, out, 78)
        records = list(v.records(out / "ratings_01.csv", v.FORM))
        self.assertEqual(sorted(row["shot_id"] for row in records), sorted(self.shots))
        self.assertTrue(all(row["rater_id"] == "r1" and "player_id" not in row and
                            not any(row[item] for item in v.WEIGHTS) for row in records))
        with self.assertRaises(FileExistsError):
            v.prepare(self.shots, self.panel, out, 78)

    def test_scores_and_missing(self):
        self.rows[0][2:8] = [1, 2, 3, 4, 5, 3]
        totals, missing = v.parse_ratings(self.ratings(self.rows), self.shots, self.panel)
        self.assertEqual(totals["s1", "r1"], 53.75)
        self.assertEqual(totals["s1", "r2"], 0)
        self.assertEqual(totals["s5", "r1"], 100)
        self.assertIsNone(totals["s5", "r2"])
        self.assertEqual(missing["follow"], 1)

    def test_icc_absolute_and_tied_ranks(self):
        single, average = v.icc([[0, 10], [10, 20], [20, 30]])
        self.assertAlmostEqual(single, 2 / 3)
        self.assertAlmostEqual(average, 0.8)
        self.assertEqual(v.icc([[10, 10], [10, 10]]), (None, None))
        self.assertIsNone(v.spearman([10, 10], [20, 30]))
        self.assertAlmostEqual(v.spearman([1, 2, 2], [8, 2, 1]), -(3**0.5) / 2)

    def test_repeated_players_and_coverage(self):
        forms = self.ratings(self.rows)
        model = self.model([["s4", "NA"], ["s1", 0], ["s3", 80], ["s2", 25]])
        result = v.analyze(self.shots, self.panel, forms, model, 100, 54)
        self.assertEqual(result, v.analyze(self.shots, self.panel, forms, model, 100, 54))
        self.assertEqual(result["players"], 4)
        self.assertEqual(result["coverage"]["prediction_rows_missing"], 1)
        self.assertEqual(result["coverage"]["declared_na"], 1)
        self.assertEqual(result["coverage"]["matched_over_all"], 3 / 5)
        self.assertEqual(result["coverage"]["matched_over_complete"], 3 / 4)
        self.assertEqual(result["metrics"]["mae"], 10)
        self.assertEqual(result["metrics"]["player_equal_mae"], 15)
        self.assertAlmostEqual(result["metrics"]["spearman"], 1)
        self.assertEqual(result["metrics"]["icc_A_1"], 1)
        self.assertEqual(result["metrics"]["icc_A_k"], 1)
        self.assertNotIn("mae", v.analyze(self.shots, self.panel, forms, rounds=0)["metrics"])

    def test_reject_bad_entries(self):
        for value in ("", "NA", "NaN", 0, 6, 1.2, "2.0"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                rows = [r.copy() for r in self.rows]
                rows[0][2] = value
                v.parse_ratings(self.ratings(rows), self.shots, self.panel)
        for value in ("", "-1", "nan", "inf", "100.01"):
            with self.subTest(value=value), self.assertRaises(ValueError):
                v.read_predictions(self.model([["s1", value]]), self.shots)
        for bad in (self.rows[1:], self.rows + [self.rows[0]]):
            with self.assertRaises(ValueError):
                v.parse_ratings(self.ratings(bad), self.shots, self.panel)
        with self.assertRaises(ValueError):
            v.read_predictions(self.model([["s1", 0], ["s1", 0]]), self.shots)
        with self.assertRaises(ValueError):
            v.read_predictions(self.model([["unknown", 50]]), self.shots)

    def test_content(self):
        reviews = [[rater, item, 3, ""] for rater in self.panel for item in v.WEIGHTS]
        reviews[0][2] = 2
        output = v.content([self.csv("review.csv", v.REVIEW, reviews)], self.panel)
        self.assertEqual(output["I_CVI"]["balance"], 0.5)
        self.assertAlmostEqual(output["S_CVI_Ave"], 11 / 12)
        self.assertAlmostEqual(output["S_CVI_UA"], 5 / 6)
        with self.assertRaises(ValueError):
            v.content([self.csv("review.csv", v.REVIEW, reviews[:-1])], self.panel)


if __name__ == "__main__":
    unittest.main()
