"""Rebuild the paired preprocessing study from the original VisA photographs."""

import argparse
import csv
import json
from pathlib import Path

import torch
from PIL import Image

import model
from evaluate import records

MODES = ("full", "crop", "stencil")


def load(path, family, mode):
    with Image.open(path) as source:
        image = source.convert("RGB")
    if mode == "full":
        return image.resize(model.SIZE, Image.Resampling.BILINEAR), image.size
    crop = model.view(family, image)
    if mode == "stencil":
        crop = model.apply(family, crop)
    return crop, image.size


def peak_hit(root, case, size, mode, grid):
    family = case["family"]
    y, x = divmod(int(grid.argmax()), grid.shape[1])
    left, top, right, bottom = ((0, 0, *size) if mode == "full"
                                else model.bounds(family, size))
    u = (left + (x + .5) * (right - left) / grid.shape[1]) / size[0]
    v = (top + (y + .5) * (bottom - top) / grid.shape[0]) / size[1]
    name = Path(case["image"]).stem + ".png"
    with Image.open(root / family / "Data/Masks/Anomaly" / name) as mask:
        return int(mask.getpixel((int(u * mask.width), int(v * mask.height))) > 0)


def score_condition(root, family, net, refs, cases, mode):
    images = [load(root / name, family, mode)[0] for name in refs]
    bank = model.make_bank(net, images)
    for start in range(0, len(cases), 16):
        group = cases[start:start + 16]
        batch = [load(root / case["image"], family, mode) for case in group]
        photos, sizes = zip(*batch)
        grids = next(model.maps(bank, model.features(photos, net)))
        for case, size, grid in zip(group, sizes, grids, strict=True):
            hit = (peak_hit(root, case, size, mode, grid)
                   if case.get("label") == "anomaly" else "")
            yield model.score(grid), hit


def compare(root, family, net, tests):
    directory = model.OUT / family
    cfg = json.loads((directory / "config.json").read_text())
    refs = cfg["references"]
    with (directory / "calibration.csv").open(newline="") as source:
        calibration = list(csv.DictReader(source))
    cases = calibration + tests
    ids = refs + [r["image"] for r in cases]
    if len(refs) != 32 or len(calibration) != 100 or len(set(ids)) != len(ids):
        raise ValueError(f"Unexpected split for {family}")
    rows = [dict(image=case["image"]) for case in cases]
    for mode in MODES:
        values = list(score_condition(root, family, net, refs, cases, mode))
        cutoff = sorted(score for score, _ in values[:100])[95]
        if mode == "stencil" and abs(cutoff - cfg["alert"]) > 1e-5:
            raise ValueError(f"Calibration mismatch for {family}")
        for case, row, (score, hit) in zip(cases, rows, values, strict=True):
            if mode == "stencil":
                if (abs(score - float(case["score"])) > 1e-5
                        or str(hit) != case.get("hit", "")
                        or ("raw" in case and (score > cutoff) != (case["raw"] == "alert"))):
                    raise ValueError(f"Release mismatch for {case['image']}")
            row[mode] = score
            row[mode + "_hit"] = hit
        print(f"{family} {mode} P95 {cutoff:.7f}", flush=True)
    return rows


@torch.inference_mode()
def run(root, output):
    if output.exists():
        raise FileExistsError(output)
    torch.set_num_threads(2)
    net = model.encoder()
    tests = records()
    rows = []
    for family in sorted(model.BOX):
        subset = [r for r in tests if r["family"] == family]
        rows.extend(compare(root, family, net, subset))
    with output.open("x", newline="") as stream:
        writer = csv.DictWriter(stream, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    run(args.data, args.output)
