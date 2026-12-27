# AnomalyForge

**Visual anomaly detection for printed circuit boards · 32 healthy references per board family**

The left sensor is missing. Can a model find the empty mounting pad using only healthy boards as references?

![AnomalyForge shows the original board, the cropped model input and a heatmap with the strongest response over the missing left sensor.](docs/inspection.png)

[**Download the offline demo**](https://github.com/Amirh-Alipour/AnomalyForge/raw/refs/tags/v1.0.0/Demo.html) · [Run locally](#inspect-a-photo-locally) · [Experiment log](results/audit.md) · [راهنمای فارسی](GUIDE-FA.md)

Open **Demo.html** in a desktop browser. All 802 test cases are included, with no installation or network connection required. Choose **Missing sensor**, predict where the model will respond, then reveal the human annotation.

## What triggered the alert?

The local app lets you inspect the five patches that contribute most to the image score. Select a patch to see its closest healthy match. Here the model compares the exposed mounting pad with the metal mesh that normally covers it.

![A selected point on the empty pad beside its closest healthy reference, image 0767, and the five distances whose mean is 0.38566.](docs/patch-match.png)

## Finding a defect and locating it are two different tests

On four fixed camera views from VisA, **321 of 400 defective images** crossed the alert threshold. In **211 of those 321**, the strongest response also landed inside the annotated defect. The other 110 alerts show why an image score alone cannot tell an inspector where to look.

Try these two cases in the demo. The amber ring marks the strongest response. Green shows the annotated defect where one exists.

| **Small miss** · Defective board | **Edge review** · Healthy board |
|:---|:---|
| ![Peak inside a tiny annotated defect near the lower edge of the board](docs/miss.png) | ![Peak on the gray background below a healthy board](docs/edge.png) |
| The peak finds the damaged spot, but the score of **0.0923** falls below both thresholds. | The score of **0.1260** exceeds the alert threshold. The peak falls on the background, so the app requests an edge check. |

**Why keep any background?** A tight crop can hide bent pins. On PCB1 and PCB2, a stricter mask reduced the number of healthy photos requiring attention under a simulated faint spot from 158 to 36 out of 200. It also lost eight previously detected bent leads. The released version keeps clearance around the pins and flags suspicious edge responses for review. [Read the paired comparison](results/audit.md#alternative-rejected-at-release).

## Benchmark results

Each board family uses 32 healthy references and 100 separate healthy calibration photos. Results use one reference draw (seed 707). The raw alert threshold is the 95th percentile of each family's calibration scores.

| Measure | Result |
|:---|---:|
| Macro AUROC across four families (ranking) | **0.9501** |
| Defective images above threshold (recall) | **321 / 400** · 80.25% |
| Healthy images above threshold (false alarm rate) | **26 / 402** · 6.47% |
| Small defects above threshold (mask under 0.25% of image area) | 111 / 169 |
| Peak inside the defect mask at any score | 256 / 400 |
| Defects below both thresholds | 30 / 400 |

[Per-image scores](results/test.csv) · [Results summary](results/summary.json) · [Reproduce the results](#verify)

<details>
<summary><strong>How would the app route all 802 images?</strong></summary>

Raw scores include images the app would withhold. Input checks and edge review change which alerts go directly to the inspector.

| Ground truth | Direct alert | Check edge | Review band | Check input | Below |
|---|---:|---:|---:|---:|---:|
| Defective | 174 | 108 | 46 | 42 | 30 |
| Healthy | 2 | 19 | 44 | 17 | 320 |

No human decisions are assumed. A low score cannot certify health. The [release audit](results/audit.md) includes another 400 healthy photos and controlled background interference.

</details>

## Inspect a photo locally

Tested with Python 3.12 on Linux CPU. In a virtual environment run the following from the repository root.

~~~sh
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python app.py
~~~

Open http://127.0.0.1:8765 and select PCB 01. Try the three JPEGs in samples. The initial run may download about 45 MB of ImageNet weights. The local server receives one image at a time and does not save it. The original photograph, model input, anomaly map and five matched reference patches are displayed together. JSON export includes the score, thresholds and routing decision. Use only a matching board family, camera angle and framing. The input screen can reject a bad view but cannot establish identity.

## How it works

1. Crop the fixed rectangle before resizing. Mask selected margins in the 384 × 288 crop. Keep space around leads.
2. Extract normalized layer 2 and 3 features from an ImageNet ResNet-18 with frozen weights. Match each cell against reference patches within a one-cell radius on a 48 × 36 grid.
3. Average the five largest nearest-neighbor cosine distances. Use the higher order statistics at the 85th and 95th percentiles of healthy calibration scores. Comparisons are strictly greater than the cutoffs.
4. Withhold unsuitable views. Send a high score near the margin to edge review. Check peak location against the original mask for evaluation only.

The same official images informed development. The detector was evaluated on VisA and has no independent factory validation. The overlay displays patch distances, not a segmentation or the cause of an alert.

## Verify

~~~sh
python -m unittest discover -s tests -v
python evaluate.py
~~~

The second command recomputes metrics from the supplied records using the standard library. To run the frozen detector again on all original test photos, use the commands below. Allow about 4 GB of free storage. The replay checks scores, decisions and mask hits against the stored results. Optional browser checks require Playwright, Chromium on PATH and the local server running.

~~~sh
python fetch.py data
python evaluate.py --data data
~~~

## Credits and scope

Code under [MIT](LICENSE). Photos and masks adapted from [VisA by Zou et al.](https://github.com/amazon-science/spot-diff), [CC BY 4.0](LICENSE-DATASET), cropped, resized or compressed for the app and replay. Torchvision supplies the pretrained weights separately. This project uses AI-assisted development. Its contribution is a reproducible inspection workflow and error analysis using an established backbone.

For the optional browser smoke test, run `python tests/browser.py` in a second terminal. The test uses synthetic UI actions. It does not evaluate human reviewers.
