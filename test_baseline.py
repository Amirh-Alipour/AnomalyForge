"""Check the frozen operating point and the separation of healthy references."""

import csv
import json
import unittest

from evaluate import RESULTS, evaluate


class BaselineTest(unittest.TestCase):
    def test_split(self):
        refs = (RESULTS / "references.txt").read_text().splitlines()
        with (RESULTS / "scores.csv").open(newline="") as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(refs), 32)
        self.assertEqual(len(rows), 260)
        self.assertEqual(len(set(refs + [r["image"] for r in rows])), 292)
        self.assertTrue(all("/Normal/" in r for r in refs))
        self.assertEqual(
            sum(r["role"] == "calibration" and r["label"] == "normal" for r in rows), 60
        )
        for label in ("normal", "anomaly"):
            self.assertEqual(
                sum(r["role"] == "test" and r["label"] == label for r in rows), 100
            )

    def test_p95(self):
        expected = json.loads((RESULTS / "metrics.json").read_text())["32"]
        for key, value in evaluate().items():
            self.assertAlmostEqual(expected[key], value)

    def test_tradeoff(self):
        for key in ("tp", "fp"):
            self.assertGreaterEqual(evaluate(80)[key], evaluate(95)[key])
