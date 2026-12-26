"""Recompute image-level metrics from exported VisA PCB1 scores. Standard library only."""

import csv
from math import ceil
from pathlib import Path

RESULTS = Path(__file__).resolve().parent / "results" / "pcb1"


def evaluate(percentile=95):
    if not 0 <= percentile <= 100:
        raise ValueError("Use a percentile between 0 and 100.")
    with (RESULTS / "scores.csv").open(newline="") as file:
        rows = list(csv.DictReader(file))
    cal = sorted(float(r["deep32"]) for r in rows if r["role"] == "calibration")
    threshold = cal[ceil((len(cal) - 1) * percentile / 100)]

    def test_scores(label):
        return [
            float(r["deep32"])
            for r in rows
            if r["role"] == "test" and r["label"] == label
        ]

    pos, neg = test_scores("anomaly"), test_scores("normal")
    wins = sum((x > y) + 0.5 * (x == y) for x in pos for y in neg)
    return {
        "threshold": threshold,
        "auroc": wins / (len(pos) * len(neg)),
        "tp": sum(x > threshold for x in pos),
        "fp": sum(x > threshold for x in neg),
    }


if __name__ == "__main__":
    for p in (80, 90, 95):
        print(f"P{p}", evaluate(p))
