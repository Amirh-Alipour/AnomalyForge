import unittest

from evaluate import ROOT
from research.calibration import alerts, render


class CalibrationTests(unittest.TestCase):
    def test_strict_threshold_with_equal_scores(self):
        self.assertEqual(list(alerts([.2, .1, .1], [.05, .1, .2])), [3, 1, 0])

    def test_documented_resampling_results(self):
        self.assertIn(render(), (ROOT / "research/calibration.md").read_text())
