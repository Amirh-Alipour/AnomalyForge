"""Resample healthy calibration scores while holding test scores and banks fixed."""

import csv

import numpy as np

from evaluate import ROOT, records


def alerts(scores, thresholds):
    """Equal scores stay below the strict alert cutoff."""
    ordered = np.sort(scores)
    return len(ordered) - ordered.searchsorted(thresholds, side="right")


def quantiles(values):
    return np.quantile(values, [.025, .50, .975], method="nearest")


def simulate(repeats=10_000, seed=707):
    rng = np.random.default_rng(seed)
    test = records()
    total = np.zeros((2, repeats), dtype=int)
    for family in sorted({r["family"] for r in test}):
        with (ROOT / "bank" / family / "calibration.csv").open(newline="") as f:
            scores = np.array([float(r["score"]) for r in csv.DictReader(f)])
        if len(scores) != 100 or not np.isfinite(scores).all():
            raise ValueError(f"Expected 100 finite calibration scores for {family}")
        samples = rng.choice(scores, size=(repeats, 100), replace=True)
        p95 = np.partition(samples, 95, axis=1)[:, 95]
        counts = []
        for i, label in enumerate(("anomaly", "normal")):
            group = [r for r in test if r["family"] == family and r["label"] == label]
            values = [float(r["score"]) for r in group]
            if alerts(values, np.sort(scores)[95]) != sum(r["raw"] == "alert" for r in group):
                raise ValueError(f"Release count mismatch for {family} {label}")
            draws = alerts(values, p95)
            total[i] += draws
            counts.append(quantiles(draws))
        yield family, quantiles(p95), *counts
    yield "Total", None, quantiles(total[0]), quantiles(total[1])


def render():
    lines = ["| Family | P95 | Detected | False alarms |", "|---|---|---|---|"]
    for family, thresholds, detected, false in simulate():
        p95 = " / ".join(f"{v:.5f}" for v in thresholds) if thresholds is not None else "—"
        pos = " / ".join(map(str, detected))
        neg = " / ".join(map(str, false))
        lines.append(f"| {family} | {p95} | {pos} | {neg} |")
    return "\n".join(lines)


if __name__ == "__main__":
    print(render())
