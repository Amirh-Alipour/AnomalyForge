"""Offline checks for the shipped image records. No model weights required."""
import json
import unittest

from evaluate import ROOT, family_report, metrics, records


class FamilyReportTests(unittest.TestCase):
    def test_published_totals(self):
        rows = records()
        self.assertEqual(metrics(rows), json.loads((ROOT / "results/summary.json").read_text()))
        report = family_report(rows)
        self.assertEqual(set(report), {"pcb1", "pcb2", "pcb3", "pcb4"})
        self.assertEqual(sum(r["defective"] for r in report.values()), 400)
        for route, alerts, misses in (("raw", 321, 110), ("direct", 174, 29)):
            self.assertEqual(sum(r[route]["alerts"] for r in report.values()), alerts)
            self.assertEqual(sum(r[route]["outside_mask"] for r in report.values()), misses)

    def test_withheld_board_and_healthy_alert(self):
        defect = dict(family="A", label="anomaly", raw="alert", live="withheld", hit="0")
        healthy = dict(family="B", label="normal", raw="alert", live="alert", hit="")
        report = family_report([defect, healthy])
        self.assertEqual(report["A"]["raw"], {"alerts": 1, "outside_mask": 1})
        self.assertEqual(report["A"]["direct"], {"alerts": 0, "outside_mask": 0})
        self.assertEqual(report["B"]["defective"], 0)
        self.assertEqual(report["B"]["raw"]["alerts"], 0)

    def test_missing_hit_is_not_a_success(self):
        with self.assertRaises(ValueError):
            family_report([dict(family="A", label="anomaly", raw="alert", live="alert", hit="")])
