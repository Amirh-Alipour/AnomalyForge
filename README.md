# AnomalyForge

AnomalyForge compares patches of a circuit board image with 32 healthy references of the same board type. A frozen ResNet-18 supplies the features. The evaluation checks both the image score and the location of the strongest response against the VisA annotations.

In the example below, the strongest response lands on the missing sensor. The orange region above the board also contributes to the heatmap. The [mask experiment](results/audit.md#alternative-rejected-at-release) explores the trade-off between suppressing background responses and missing bent leads.

![AnomalyForge shows the original board, the cropped model input and a heatmap with the strongest response over the missing left sensor.](docs/inspection.png)

[**Download the offline demo**](https://github.com/Amirh-Alipour/AnomalyForge/raw/refs/tags/v1.0.0/Demo.html) · [Run locally](#inspect-a-photo-locally) · [Research record](research/decisions.md) · [Mask experiment](results/audit.md) · [Release history](CHANGELOG.md)

Open **Demo.html** in a browser to inspect the 802 VisA test images in this study offline. Select **Missing sensor** to compare the heatmap with the annotated defect.

## Design and development

Amirhossein Alipour designed the inspection workflow around two questions. Does a board look unusual among healthy examples of its type? Does the strongest response fall on the defect? The [background response in the sensor example](https://github.com/Amirh-Alipour/AnomalyForge/commit/a9681a4a787cd14843a612b6890fb77590d6a086) explains why these checks matter. A [test in Alipour’s follow-up commit](https://github.com/Amirh-Alipour/AnomalyForge/commit/8ac257528488f06d93cc374427d51eb621fac661) catches a [routing error that leaves every summary metric unchanged](research/decisions.md#what-does-the-regression-test-catch).

AI wrote the [initial PCB1 matcher](https://github.com/Amirh-Alipour/AnomalyForge/blob/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8/forge.py), helped build the demo and inspection interface, and assisted with code and documentation for the [four-family release](CHANGELOG.md). Codex added the [family report and checks](https://github.com/Amirh-Alipour/AnomalyForge/pull/2) and ran the [follow-up studies](#follow-up-studies). The [development record](research/decisions.md#development-record) links each stage to its source.

## Inside a single prediction

In the Python app, you can click through the five patches that contribute to the score. For the patch below, the closest match in the reference set is a piece of metal mesh on board `0767.JPG`. The same spot on the test board is bare.

![A selected point on the empty pad beside its closest healthy reference, image 0767, and the five distances whose mean is 0.38566.](docs/patch-match.png)

## Where the model pointed

Of the 400 defective images, 321 scored above the alert threshold. In **110 of those 321**, the strongest response fell outside the annotated defect. That includes points elsewhere on the board as well as points on the background. The count alone cannot identify the cause of each alert.

The examples below show how the score and the peak location can disagree.

The amber circle marks that point. Green marks the annotated defect.

| **Small miss** · Defective board | **Edge review** · Healthy board |
|:---|:---|
| ![Peak inside a tiny annotated defect near the lower edge of the board](docs/miss.png) | ![Peak on the gray background below a healthy board](docs/edge.png) |
| The peak finds the damaged spot, but the score of **0.0923** falls below both thresholds. | The score of **0.1260** exceeds the alert threshold. The peak falls on the background, so the app requests an edge check. |

### What changes after the app routes an alert?

Among the 400 defective images, 174 went straight to an inspector as direct alerts. The peak fell outside the annotation in **29 of those 174**. The app diverts some images for other checks, so the set of boards changes while the heatmaps stay the same. Comparing 29/174 with 110/321 does not establish that localization improved.

The [test](tests/test_release.py#L66) checks both counts in [the image records](results/test.csv). For the first count, filter to `label=anomaly` and `live=alert`, then count rows with `hit=0`. Switch from `live` to `raw` for the second count.

Run `python evaluate.py --by-family` to see the same counts per family from the stored records. For example, among 100 defective images in each family, PCB1 has 73 raw alerts and 25 direct alerts. PCB4 has 98 and 69. Each `outside_mask` count belongs to its own alert group. A group with zero alerts has no measurable miss rate.

### Why the mask leaves space around the pins

A tighter mask reduced sensitivity to the background. In a test with a faint artificial spot added to 200 healthy photos from PCB1 and PCB2, the number of images needing review or an alert fell from 158 to 36.

The same change reduced detections from 150 to 96 on 200 defective boards. Eight previously detected bent leads were missed. The released mask therefore keeps a margin around the pins and routes high scores near the edge to a visual check.

[Mask comparison and test conditions](results/audit.md#alternative-rejected-at-release)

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

These counts stop at the app's decision. The study did not measure how often inspectors caught defects during review. The [full audit](results/audit.md) also covers 400 additional healthy photos.

</details>

## Follow-up studies

| Question | Evidence |
|---|---|
| [Which PCB1 predictions changed between releases?](research/decisions.md) | The four-family release caught 51 additional defects on the same 200 PCB1 images. On ten defects the peak moved outside the annotation. The reference sets also changed. |
| [What did the crop and mask contribute?](research/README.md) | Out of 169 small defects, the full frame caught 61, the crop caught 95 and the masked crop caught 111. False alarms were 31, 28 and 26 out of 402 healthy images, respectively. Each condition used its own calibration. |
| [How sensitive is P95 to the calibration sample?](research/calibration.md) | On PCB2, the middle 95% of resampled detection counts ran from 26 to 80 out of 100 defects with fixed test scores. |

## Inspect a photo locally

Tested with Python 3.12 on Linux CPU. In a virtual environment run the following from the repository root.

~~~sh
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python app.py
~~~

Open http://127.0.0.1:8765, select **PCB 01** and try the three JPEGs in [samples](samples). The first run may download about 45 MB of ImageNet weights. The server processes each image locally without saving it. The JSON export contains the score, thresholds and decision.

Use the same board type, angle and framing as the references. The app can catch some framing errors, but it can't verify the board type.

## How the score works

1. Crop each image to a fixed rectangle, resize it to 384 × 288 and mask the margins around the board.
2. Extract features from layers 2 and 3 of a frozen ImageNet ResNet-18. For each cell on the 48 × 36 grid, [search the healthy references](model.py#L117-L132) within one cell of the same position.
3. Keep the cosine distance to the closest match at each cell. Average the five largest distances to get the image score.
4. Compare the score with the 85th and 95th percentiles of healthy calibration scores. A score has to exceed a cutoff to cross it. The app checks framing and routes high scores near the edge for review.

The heatmap shows patch distances. Its outline can extend well beyond the defect. The annotations are used to check the peak location after scoring. The same VisA images were used during development. Performance on a new set of factory photos remains untested.

## Verify

~~~sh
python -m unittest discover -s tests -v
python evaluate.py
~~~

The second command recomputes metrics from the supplied records using the standard library. Run `python -m research.report` for the [paired comparison](research/README.md) or `python -m research.calibration` for the [resampling study](research/calibration.md).

To run the frozen detector again on all original test photos, use the commands below. Allow about 4 GB of free storage. The replay checks scores, decisions and mask hits against the stored results. Optional browser checks require Playwright, Chromium on PATH and the local server running.

~~~sh
python fetch.py data
python evaluate.py --data data
~~~

For the optional browser smoke test, run `python tests/browser.py` in a second terminal with the server running.

## Credits

The [MIT license](LICENSE) covers the code. The photos and masks come from [VisA by Zou et al.](https://github.com/amazon-science/spot-diff) under [CC BY 4.0](LICENSE-DATASET). Images were cropped, resized or compressed for the app and demo. Torchvision supplies the pretrained weights separately.
