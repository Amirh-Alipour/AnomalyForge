"""Verify the study from the committed scores. No weights or photos needed."""

import unittest

from research.report import STUDY, cutoff, index, render, study, transitions


class StudyTests(unittest.TestCase):
    def test_calibration_order_statistic(self):
        self.assertEqual(cutoff(list(reversed(range(100)))), 95)
        with self.assertRaises(ValueError):
            cutoff(list(range(99)))

    def test_equal_totals_can_hide_a_swap(self):
        self.assertEqual(transitions({"a", "b"}, {"b", "c"}), (["c"], ["a"]))

    def test_invalid_records(self):
        record = dict(image="a", full=".04", crop=".03", stencil=".02")
        with self.assertRaisesRegex(ValueError, "Duplicate"):
            index([record, record])
        for bad in ("nan", "-.1", "inf"):
            with self.subTest(score=bad), self.assertRaisesRegex(ValueError, "Invalid"):
                index([dict(record, full=bad)])

    def test_published_comparison(self):
        summary, changes = study(STUDY / "scores.csv")
        self.assertEqual(len(summary), 12)
        self.assertEqual(len(changes), 24)
        self.assertIn(render(summary, changes), (STUDY / "README.md").read_text())
        # PCB1 pilot in the pre-run protocol, including the paired losses.
        self.assertEqual([row[4] for row in summary[:3]], ["57/100", "71/100", "73/100"])
        _, _, _, gained, lost = next(
            row for row in changes if row[:3] == ("pcb1", "stencil", "all defects")
        )
        self.assertEqual(len(gained), 4)
        self.assertEqual(lost, ["pcb1/Data/Images/Anomaly/037.JPG",
                                "pcb1/Data/Images/Anomaly/096.JPG"])
