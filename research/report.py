"""Recount the paired study with the Python standard library."""

import argparse
import csv
import json
import math
from pathlib import Path

from evaluate import ROOT, records

STUDY = ROOT / "research"
MODES = ("full", "crop", "stencil")


def read_rows(path):
    with path.open(newline="") as stream:
        return list(csv.DictReader(stream))


def cutoff(values):
    if len(values) != 100:
        raise ValueError("Expected 100 calibration scores")
    return sorted(values)[95]


def index(rows):
    result = {}
    for row in rows:
        name = row["image"]
        if name in result:
            raise ValueError(f"Duplicate image {name}")
        for mode in MODES:
            score = float(row[mode])
            if not math.isfinite(score) or not 0 <= score <= 1:
                raise ValueError(f"Invalid distance for {name}")
        result[name] = row
    return result


def transitions(before, after):
    """Return gained and lost image IDs so equal net counts remain auditable."""
    return sorted(after - before), sorted(before - after)


def analyze(family, tests, scores):
    directory = ROOT / "bank" / family
    cfg = json.loads((directory / "config.json").read_text())
    cal = read_rows(directory / "calibration.csv")
    names = [r["image"] for r in cal + tests]
    refs = cfg["references"]
    if len(refs) != 32 or len(set(names + refs)) != len(names) + len(refs):
        raise ValueError(f"Overlapping or duplicated image paths in {family}")
    for case in cal + tests:
        name = case["image"]
        row = scores[name]
        if abs(float(row["stencil"]) - float(case["score"])) > 1e-5:
            raise ValueError(f"Changed release score for {name}")
        for mode in MODES:
            hit = row[mode + "_hit"]
            valid = ("0", "1") if case.get("label") == "anomaly" else ("",)
            if hit not in valid:
                raise ValueError(f"Invalid peak hit for {name}")
        if row["stencil_hit"] != case.get("hit", ""):
            raise ValueError(f"Changed release peak for {name}")

    defects = {r["image"] for r in tests if r["label"] == "anomaly"}
    small = {r["image"] for r in tests if r["small"] == "1"}
    healthy = {r["image"] for r in tests if r["label"] == "normal"}
    summary, changes = [], []
    previous = None
    for mode in MODES:
        p95 = cutoff([float(scores[r["image"]][mode]) for r in cal])
        alerts = {name for name in defects | healthy if float(scores[name][mode]) > p95}
        if mode == "stencil":
            expected = {r["image"] for r in tests if r["raw"] == "alert"}
            if alerts != expected or abs(p95 - cfg["alert"]) > 1e-5:
                raise ValueError(f"Changed release decisions for {family}")
        hits = sum(int(scores[name][mode + "_hit"]) for name in defects)
        summary.append((family, mode, f"{p95:.5f}", f"{len(alerts & small)}/{len(small)}",
                        f"{len(alerts & defects)}/{len(defects)}",
                        f"{len(alerts & healthy)}/{len(healthy)}", f"{hits}/{len(defects)}"))
        if previous is not None:
            for group, ids in (("small", small), ("all defects", defects), ("healthy", healthy)):
                gained, lost = transitions(previous & ids, alerts & ids)
                changes.append((family, mode, group, gained, lost))
        previous = alerts
    return summary, changes


def study(path):
    tests = records()
    scores = index(read_rows(path))
    families = sorted({r["family"] for r in tests})
    expected = {r["image"] for r in tests}
    for family in families:
        expected.update(r["image"] for r in read_rows(ROOT / "bank" / family / "calibration.csv"))
    if scores.keys() != expected:
        raise ValueError("Score IDs differ from the release test and calibration IDs")
    summary, changes = [], []
    for family in families:
        subset = [r for r in tests if r["family"] == family]
        rows, pairs = analyze(family, subset, scores)
        summary.extend(rows)
        changes.extend(pairs)
    return summary, changes


def table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(map(str, row)) + " |" for row in lines)


def render(summary, changes):
    columns = ["Family", "Input", "P95", "Small", "All defects", "False alarms", "Peak hits"]
    paired = []
    for family, mode, group, gained, lost in changes:
        if group == "small":
            step = "Full → crop" if mode == "crop" else "Crop → stencil"
            paired.append((family, step, len(gained), len(lost), f"{len(gained)-len(lost):+d}"))
    return (table(columns, summary) + "\n\n"
            + table(["Family", "Small defects", "Gained", "Lost", "Net"], paired))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scores", type=Path, default=STUDY / "scores.csv")
    parser.add_argument("--changes", action="store_true", help="Print paths for changed alerts")
    args = parser.parse_args()
    summary, changes = study(args.scores)
    if args.changes:
        for family, mode, group, gained, lost in changes:
            print(family, mode, group, "gained", gained, "lost", lost)
    else:
        print(render(summary, changes))
