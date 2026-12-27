# AnomalyForge

**Can a model flag a damaged circuit board using only healthy reference photos, and does it point to the right place?**

[Offline demo](Demo.html) · [Measured results](results/summary.json) · [Per-image scores](results/test.csv) · [راهنمای فارسی](GUIDE-FA.md)

Download and open **Demo.html** in a desktop browser. It contains all 802 test cases and works offline. Select **Missing sensor** and reveal the annotation. Try **Small miss** to see a correct location with a score too low to trigger an alert. **Edge review** shows a healthy board that fooled the model.

![AnomalyForge inspection of a missing sensor with the human mask visible](preview.png)

## Findings

Four fixed VisA camera views, one reference draw (seed 707). Each board family has 32 healthy references and 100 separate healthy calibration photos. At the family-specific P95 cutoff the detector flagged **321 of 400 defects** and **26 of 402 healthy images**. Macro AUROC was **0.9501**. It measures ranking, not detection rate.

| Check | Result |
|---|---:|
| Raw recall | 80.25% |
| Raw false alarm rate | 6.47% |
| Small defects flagged, mask area under 0.25% | 111 / 169 |
| Strongest response in the annotation | 256 / 400 |
| Defects below both thresholds | 30 / 400 |

The headline counts use all raw scores, including cases the local input check would withhold. The actual workflow is more conservative.

| Ground truth | Direct alert | Check edge | Review band | Check input | Below |
|---|---:|---:|---:|---:|---:|
| Defective | 174 | 108 | 46 | 42 | 30 |
| Healthy | 2 | 19 | 44 | 17 | 320 |

No human decisions are assumed. A low score cannot certify health. Additional healthy photographs, perturbations and the rejected alternative are documented in [the release audit](results/audit.md).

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
