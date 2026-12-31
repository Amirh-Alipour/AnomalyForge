"""Recount the shipped results or run a numerical replay on VisA originals."""

import argparse
import csv
import json
from collections import Counter
from math import isclose
from pathlib import Path
from statistics import mean

ROOT = Path(__file__).resolve().parent


def records():
    with (ROOT / "results/test.csv").open(newline="") as f:
        return list(csv.DictReader(f))


def metrics(rows):
    pos = [r for r in rows if r["label"] == "anomaly"]
    neg = [r for r in rows if r["label"] == "normal"]

    def alerts(group):
        return sum(r["raw"] == "alert" for r in group)

    auc = []
    for cat in sorted({r["family"] for r in rows}):
        p = [float(r["score"]) for r in pos if r["family"] == cat]
        n = [float(r["score"]) for r in neg if r["family"] == cat]
        auc.append(
            sum((a > b) + 0.5 * (a == b) for a in p for b in n) / (len(p) * len(n))
        )
    small = [r for r in pos if r["small"] == "1"]
    edge = [r for r in pos if r["edge"] == "1"]
    return {
        "macro_auroc": round(mean(auc), 6),
        "detected": alerts(pos),
        "false_alarms": alerts(neg),
        "peak_hits": sum(int(r["hit"]) for r in pos),
        "small_detected": alerts(small),
        "edge_detected": alerts(edge),
        "edge_hits": sum(int(r["hit"]) for r in edge),
        "live_defective": dict(Counter(r["live"] for r in pos)),
        "live_healthy": dict(Counter(r["live"] for r in neg)),
    }


def family_report(rows):
    """Count peak misses among defective alerts, separately for each route."""
    report = {}
    for family in sorted({r["family"] for r in rows}):
        defects = [r for r in rows if r["family"] == family and r["label"] == "anomaly"]
        counts = {"defective": len(defects)}
        for route, field in (("raw", "raw"), ("direct", "live")):
            alerts = [r for r in defects if r[field] == "alert"]
            if any(r["hit"] not in ("0", "1") for r in alerts):
                raise ValueError(f"Missing or invalid peak hit for {family}")
            counts[route] = {
                "alerts": len(alerts),
                "outside_mask": sum(r["hit"] == "0" for r in alerts),
            }
        report[family] = counts
    return report


def verify_peak(row, u, v):
    # Checking the hit flag alone cannot detect a shifted marker on the same mask.
    if not (
        isclose(u, float(row["u"]), abs_tol=1e-8)
        and isclose(v, float(row["v"]), abs_tol=1e-8)
    ):
        raise ValueError(f"Peak coordinate mismatch on {row['image']}")


def replay(data, rows):
    import torch
    from PIL import Image

    from intake import check
    from model import (
        action,
        apply,
        bounds,
        features,
        maps,
        prepare_crop,
        route,
        score,
        view,
    )

    torch.set_num_threads(2)
    with torch.inference_mode():
        for c in sorted({r["family"] for r in rows}):
            net, bank, _ = prepare_crop(c)
            cfg = json.loads((ROOT / "bank" / c / "config.json").read_text())
            cases = [r for r in rows if r["family"] == c]
            for i in range(0, len(cases), 16):
                group = cases[i : i + 16]
                images = []
                for r in group:
                    with Image.open(data / r["image"]) as f:
                        images.append(f.convert("RGB"))
                q = features([apply(c, view(c, im)) for im in images], net)
                for im, r, m in zip(images, group, next(maps(bank, q)), strict=True):
                    value = score(m)
                    y, x = divmod(int(m.argmax()), 48)
                    raw = action(value, cfg)
                    live = route(c, x, y, raw) if check(c, im)["valid"] else "withheld"
                    if (
                        not isclose(value, float(r["score"]), abs_tol=1e-5)
                        or raw != r["raw"]
                        or live != r["live"]
                    ):
                        raise ValueError(f"Score or decision mismatch on {r['image']}")
                    l, t, right, b = bounds(c, im.size)
                    u = (l + (x + 0.5) * (right - l) / 48) / im.width
                    v = (t + (y + 0.5) * (b - t) / 36) / im.height
                    verify_peak(r, u, v)
                    if r["label"] == "anomaly":
                        with Image.open(
                            data
                            / c
                            / "Data/Masks/Anomaly"
                            / (Path(r["image"]).stem + ".png")
                        ) as gt:
                            if int(
                                gt.getpixel((int(u * gt.width), int(v * gt.height))) > 0
                            ) != int(r["hit"]):
                                raise ValueError(f"Peak mismatch on {r['image']}")
                print(c, i + len(group), flush=True)
    print("Verified", len(rows), "images")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path)
    parser.add_argument("--by-family", action="store_true",
                        help="Report raw and direct peak misses on defective boards by family")
    args = parser.parse_args()
    rows = records()
    print(json.dumps(family_report(rows) if args.by_family else metrics(rows), indent=2))
    if args.data:
        replay(args.data, rows)
