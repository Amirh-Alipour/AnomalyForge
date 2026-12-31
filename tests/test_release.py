import csv
import json
import unittest

from PIL import Image

from evaluate import ROOT, metrics, records, verify_peak
from intake import check
from model import BOX, action, bounds, view


class Verify(unittest.TestCase):
    def test_metrics(self):
        rows = records()
        self.assertEqual(len(rows), 802)
        self.assertEqual(len({r["image"] for r in rows}), 802)
        self.assertEqual(sum(r["small"] == "1" for r in rows), 169)
        self.assertEqual(sum(r["edge"] == "1" for r in rows), 25)
        self.assertEqual(
            metrics(rows), json.loads((ROOT / "results/summary.json").read_text())
        )

    def test_isolation_and_thresholds(self):
        for c in BOX:
            group = [r for r in records() if r["family"] == c]
            cfg = json.loads((ROOT / "bank" / c / "config.json").read_text())
            with (ROOT / "bank" / c / "calibration.csv").open() as f:
                cal = list(csv.DictReader(f))
            ids = cfg["references"] + [r["image"] for r in cal + group]
            self.assertEqual(len(set(ids)), 132 + len(group))
            scores = sorted(float(r["score"]) for r in cal)
            self.assertEqual([cfg["review"], cfg["alert"]], [scores[85], scores[95]])
            self.assertEqual(action(cfg["alert"], cfg), "review")
            self.assertEqual(action(cfg["review"], cfg), "below")
            for r in group:
                self.assertEqual(action(float(r["score"]), cfg), r["raw"])

    def test_exterior(self):
        for c in BOX:
            im = Image.new("RGB", (841, 661), "white")
            other = Image.new("RGB", im.size, "black")
            box = bounds(c, im.size)
            other.paste(im.crop(box), box)
            self.assertEqual(view(c, other).tobytes(), view(c, im).tobytes())

    def test_intake(self):
        with Image.open(ROOT / "samples/pcb1-A046.JPG") as im:
            self.assertTrue(check("pcb1", im)["valid"])
            self.assertFalse(check("pcb2", im)["valid"])
        self.assertFalse(check("pcb1", Image.new("RGB", (800, 600)))["valid"])

    def test_demo_matches_csv(self):
        raw = (
            (ROOT / "Demo.html")
            .read_text()
            .split("const [rows, m] = ", 1)[1]
            .split(";\n", 1)[0]
        )
        deck, summary = json.loads(raw)
        self.assertEqual(summary, metrics(records()))
        configs = {c: json.loads((ROOT / "bank" / c / "config.json").read_text()) for c in BOX}
        for saved, shown in zip(records(), deck, strict=True):
            cfg = configs[saved["family"]]
            self.assertEqual((shown["p85"], shown["p95"]), (cfg["review"], cfg["alert"]))
            for k, v in saved.items():
                self.assertEqual(str(shown[k]), v)
            self.assertEqual(bool(shown["mask"]), saved["label"] == "anomaly")

    def test_peak_location_among_defective_alerts(self):
        defects = [r for r in records() if r["label"] == "anomaly"]
        for field, expected_total, expected_outside in (
            ("raw", 321, 110), ("live", 174, 29)
        ):
            with self.subTest(field=field):
                alerts = [r for r in defects if r[field] == "alert"]
                self.assertEqual(len(alerts), expected_total)
                self.assertTrue(all(r["hit"] in ("0", "1") for r in alerts))
                self.assertEqual(sum(r["hit"] == "0" for r in alerts), expected_outside)

    def test_peak_coordinates_even_when_hit_is_unchanged(self):
        row = dict(image="sample", hit="1", u="0.25", v="0.75")
        verify_peak(row, .25, .75)
        for u, v in ((.26, .75), (.25, .76), (float("nan"), .75)):
            with self.subTest(u=u, v=v), self.assertRaisesRegex(ValueError, "sample"):
                verify_peak(row, u, v)
