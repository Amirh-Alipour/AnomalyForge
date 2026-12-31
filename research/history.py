"""Pair the archived PCB1 scores by VisA path using a full Git checkout."""

import csv
import io
import json
import math
import subprocess
from collections import Counter

from evaluate import ROOT

BASELINE = "abe9ce5a838cdd5a5c53a77377cf3f98a05810f8"
RELEASE = "fc5e23749aa1a826887bc7c61386300c7f1ebb01"


def snapshot(commit, path):
    return subprocess.check_output(["git", "show", f"{commit}:{path}"], cwd=ROOT, text=True)


def compare():
    source = snapshot(BASELINE, "results/pcb1/scores.csv")
    old = list(csv.DictReader(io.StringIO(source)))
    calibration = sorted(float(r["deep32"]) for r in old if r["role"] == "calibration")
    threshold = calibration[math.ceil(.95 * (len(calibration) - 1))]
    baseline = {r["image"]: r for r in old if r["role"] == "test"}
    new = snapshot(RELEASE, "results/test.csv")
    release = [r for r in csv.DictReader(io.StringIO(new)) if r["family"] == "pcb1"]
    if (len(release) != 200 or len(old) != 260 or len(calibration) != 60
            or len(baseline) != 200 or baseline.keys() != {r["image"] for r in release}):
        raise ValueError("PCB1 comparison requires the same 200 distinct paths")
    refs = set(snapshot(BASELINE, "results/pcb1/references.txt").splitlines())
    cfg = json.loads(snapshot(RELEASE, "bank/pcb1/config.json"))
    print(f"Shared reference paths: {len(refs.intersection(cfg['references']))}")
    print(f"Baseline P95 {threshold:.6f} | release P95 {cfg['alert']:.6f}")
    transitions = {name: Counter() for name in ("defects", "small", "healthy", "peak hits")}
    for case in release:
        name = case["image"]
        previous = baseline[name]
        if previous["label"] != case["label"]:
            raise ValueError(f"Inconsistent labels for {name}")
        alert = float(previous["deep32"]) > threshold, case["raw"] == "alert"
        if case["label"] == "normal":
            transitions["healthy"][alert] += 1
            continue
        transitions["defects"][alert] += 1
        if case["small"] == "1":
            transitions["small"][alert] += 1
        hits = previous["peak_hit32"] == "1", case["hit"] == "1"
        transitions["peak hits"][hits] += 1
        if hits == (True, False):
            print("Lost peak hit", name, case["detail"], case["live"])
    print("Measure | both | gained | lost | neither")
    for name, counts in transitions.items():
        print(name, counts[True, True], counts[False, True], counts[True, False],
              counts[False, False], sep=" | ")


if __name__ == "__main__":
    compare()
