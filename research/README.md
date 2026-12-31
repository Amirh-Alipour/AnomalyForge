# What changed when the model saw less background?

**Cropping added more small-defect detections than the stencil in all three follow-up families.** The net gains were +9 versus +8 on PCB2, +10 versus +7 on PCB3 and +2 versus 0 on PCB4. The PCB2 difference is one image. PCB4 has only seven small defects. These comparisons meet the stated decision rule on this split.

[PCB1 comparison](#pcb1-baseline-comparison) · [Protocol](protocol.md) · [Scores](scores.csv) · [Calibration sensitivity](calibration.md) · [Reproduce](#reproduce)

## How to read the comparison

A [PCB1 pilot](protocol.md) suggested that the crop contributed more small-defect detections than the margin mask. The [original protocol](https://github.com/Amirh-Alipour/AnomalyForge/blob/269759278e3e53913ad76cb60605ec669cf5da8f/research/protocol.md) fixed the decision rule before the comparisons on PCB2–4. The rule required a larger net gain from cropping in **each** remaining family. A tie counts against the prediction. The release results were already known.

Every row uses 32 healthy references and 100 separate healthy calibration photographs from the same family. The three conditions reuse the same paths and the same frozen ResNet-18. **Full** resizes the whole photo. **Crop** resizes only the fixed rectangle. **Stencil** adds the released margin mask. Reference images receive the same preprocessing as queries.

Each condition has its own P95. An alert requires a score strictly above the 96th smallest calibration score. The first three count columns describe raw alerts, including photos that the app would withhold. Small defects occupy less than 0.25% of the original image. Peak hits count all defective images whose strongest cell center falls in the original defect mask, at any score. The second table pairs small defects by path. A gain means only the second condition triggered an alert.

| Family | Input | P95 | Small | All defects | False alarms | Peak hits |
| --- | --- | --- | --- | --- | --- | --- |
| pcb1 | full | 0.12854 | 31/67 | 57/100 | 9/100 | 38/100 |
| pcb1 | crop | 0.12631 | 44/67 | 71/100 | 10/100 | 56/100 |
| pcb1 | stencil | 0.12075 | 45/67 | 73/100 | 9/100 | 57/100 |
| pcb2 | full | 0.14510 | 9/42 | 33/100 | 6/100 | 39/100 |
| pcb2 | crop | 0.14447 | 18/42 | 64/100 | 4/100 | 58/100 |
| pcb2 | stencil | 0.13013 | 26/42 | 77/100 | 4/100 | 64/100 |
| pcb3 | full | 0.13026 | 17/53 | 48/100 | 9/101 | 36/100 |
| pcb3 | crop | 0.14953 | 27/53 | 62/100 | 8/101 | 61/100 |
| pcb3 | stencil | 0.13543 | 34/53 | 73/100 | 8/101 | 61/100 |
| pcb4 | full | 0.10967 | 4/7 | 94/100 | 7/101 | 74/100 |
| pcb4 | crop | 0.13045 | 6/7 | 98/100 | 6/101 | 75/100 |
| pcb4 | stencil | 0.13150 | 6/7 | 98/100 | 5/101 | 74/100 |

| Family | Small defects | Gained | Lost | Net |
| --- | --- | --- | --- | --- |
| pcb1 | Full → crop | 15 | 2 | +13 |
| pcb1 | Crop → stencil | 3 | 2 | +1 |
| pcb2 | Full → crop | 9 | 0 | +9 |
| pcb2 | Crop → stencil | 8 | 0 | +8 |
| pcb3 | Full → crop | 12 | 2 | +10 |
| pcb3 | Crop → stencil | 7 | 0 | +7 |
| pcb4 | Full → crop | 2 | 0 | +2 |
| pcb4 | Crop → stencil | 0 | 0 | +0 |

## Check the individual images

On PCB1, applying the stencil after cropping raises total detections from 71 to 73. Four images gain alerts (061, 079, 080, 091) and two lose them (037, 096). Inspect the paths with `--changes`. Those two losses matter if a missed defect costs more than an extra review.

On PCB2, the stencil brings eight more small defects above the threshold. The healthy false-alarm count stays at four, but P95 falls from 0.14447 to 0.13013. The [calibration study](calibration.md) shows how much leverage a few healthy images can have on that threshold.

## PCB1 baseline comparison

The [initial detector](https://github.com/Amirh-Alipour/AnomalyForge/blob/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8/results/pcb1/scores.csv) and the released model saw the same 200 PCB1 test photos. They shared no reference images and used 60 and 100 calibration images respectively. This explains why the original baseline differs from the full-frame condition above, which uses the released reference and calibration sets.

| Outcome | Both | Release only | Baseline only | Neither |
|---|---:|---:|---:|---:|
| Defect alerted | 22 | 51 | 0 | 27 |
| Small defect alerted (subset) | 5 | 40 | 0 | 22 |
| Healthy image alerted | 2 | 7 | 4 | 87 |
| Peak inside the defect at any score | 35 | 22 | 10 | 33 |

PCB1 005 illustrates one of the ten lost peak hits. Both models raised a raw alert, but only the baseline pointed to the bent lead. Run `python -m research.history` in a full Git clone to pair the archived scores by image path and list the other cases.

## Limits and decision

The cutoffs change with the preprocessing. A difference in detections includes the effect of recalibration, and false alarms can change too. The same images were used in development, with one reference draw and no verified separation by physical board. The comparison cannot establish performance on a new capture session. It also does not recreate the [rejected pin filter](../results/audit.md#alternative-rejected-at-release).

Keep the released detector unchanged. A follow-up comparison should hold the healthy false-alarm budget fixed and vary the reference set on separate capture sessions.

## Reproduce

Run from the repository root. The standard library is enough to rebuild the two preprocessing tables and list changed alerts from [the saved scores](scores.csv). Each row contains an image path, a score for each input and the corresponding peak-hit flags. Healthy and calibration images have empty hit fields. The [report](report.py) joins the paths to the release calibration lists and [test labels](../results/test.csv).

~~~sh
python -m research.report
python -m research.report --changes
~~~

For a new run, follow the [Python setup](../README.md#inspect-a-photo-locally) first. Skip the download if you already have the extracted VisA data. Use an unused output path. The replay rebuilds each reference bank from the original photos, checks stencil scores to within 0.00001 and checks raw alerts and peak hits against the release. It leaves the release files untouched.

~~~sh
python fetch.py data
python -m research.replay --data data --output data/paired.csv
python -m research.report --scores data/paired.csv
~~~

The study ran on CPU with Python 3.12 and the [pinned dependencies](../requirements.txt). The images and annotations come from [VisA by Zou et al.](https://github.com/amazon-science/spot-diff) under [CC BY 4.0](../LICENSE-DATASET). The score table contains derived measurements and image identifiers.
