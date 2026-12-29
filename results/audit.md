# Release decision

The release keeps the frozen stencil from the previous evaluation. It combines native cropping, a margin mask and explicit edge review. The live view also shows the original photograph so an operator can check regions that the mask conceals. It does not remove all background influence.

## Clean photos and controlled interference

The evaluation included 400 additional healthy VisA images, 100 per board family, excluding prior reference, calibration, evaluation and reserved lists. They produced 20 raw P95 alerts. After input checks there were 3 direct alerts, 9 edge reviews, 47 band reviews, 19 withheld inputs and 322 below threshold. These are counts of photographs. Physical independence is unknown. The 200 reserved healthy photos remain outside the experiment.

The interference test used the same 200 PCB1 and PCB2 images in each condition. The synthetic disk had a radius of 5 pixels at the 384 × 288 full-frame scale. Its center was 33% or 67% across the crop and 8% down. It may overlap hardware. “Action” means anything other than below threshold. All three conditions reuse the same originals.

| Condition | Raw alerts | Direct alerts | Any action |
|---|---:|---:|---:|
| Original | 9 | 0 | 38 |
| Left, 75% brightness retained | 106 | 0 | 158 |
| Left, 25% retained | 200 | 0 | 200 |
| Right, 25% retained | 200 | 0 | 200 |

Clean direct alerts alone therefore understate the review burden. The intervention rates cannot be interpreted as factory frequencies. No human performance or timing claims are made.

## Alternative rejected at release

The comparison tested one extra rule on PCB1 and PCB2. Keep the masked body and admit pixels in the pin clearance only within a six-pixel square radius of warm or bright metal candidates. Apply to references and queries and recompute cutoffs on the original calibration groups. The predeclared conditions included keeping previously detected bent leads and avoiding losses in overall and small-defect recall. Those conditions failed.

| Paired comparison on PCB1 and PCB2 only | Released | Rejected |
|---|---:|---:|
| P95 detections on 200 defects | 150 | 96 |
| P95 false alerts on 200 healthy test images | 13 | 13 |
| Small defects detected | 71 | 33 |
| Bent defects detected | 29 | 21 |
| Defects below P85 | 26 | 65 |
| Healthy photos requiring action with faint spot | 158 | 36 |

The eight lost bent cases were PCB1 000, 001, 006, 007, 010, 011, 012 and PCB2 000. A lower response to artificial marks did not justify those losses. No second parameter search was performed.

## Reproduction scope

The [replay command](../README.md#verify) checks the released detector on the 802 test photos. The interference and rejected-mask tables above summarize separate experiments. The repository does not include a full replay script for those two experiments.

## Interpretation

The 802 official photos have been reused during development. A peak hit tests a single cell center, not segmentation. Of 25 boundary cases, all exceeded P95 but only 12 peaks landed inside the annotated region. The stencil partially covers 11 of the 400 defect masks. The 400 additional healthy images cannot establish recall. Independent capture sessions including defective boards and actual human review are required before use in production.
