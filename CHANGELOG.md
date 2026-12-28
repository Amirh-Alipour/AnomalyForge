# AnomalyForge release history

## Changes after v1.0.0

| Date (UTC) | Change | Effect on the evaluation |
| --- | --- | --- |
| 28 Dec 2026 | [Added checks for raw and direct alerts](https://github.com/Amirh-Alipour/AnomalyForge/commit/8ac257528488f06d93cc374427d51eb621fac661) | Among defective boards, the peak missed the annotation in 110 of 321 raw alerts and 29 of 174 direct alerts. Routing changes the group under review. |
| 27 Dec 2026 | Added [inspection screenshots](https://github.com/Amirh-Alipour/AnomalyForge/commit/db794e7cd88e1ff5d0ec128b517cc7f6037f97b2), revised the [walkthrough](https://github.com/Amirh-Alipour/AnomalyForge/commit/5aff8255b613d4f85954d442c0479a3d83490359) and explained the [pin-mask experiment](https://github.com/Amirh-Alipour/AnomalyForge/commit/a9681a4a787cd14843a612b6890fb77590d6a086). | The screenshots illustrate earlier results. The release already includes the mask comparison. |

[Compare the tag with the follow-up snapshot](https://github.com/Amirh-Alipour/AnomalyForge/compare/v1.0.0...8ac257528488f06d93cc374427d51eb621fac661). The detector, reference bank, offline demo and per-image scores are identical across those two revisions.

## v1.0.0 · 27 December 2026

[GitHub release](https://github.com/Amirh-Alipour/AnomalyForge/releases/tag/v1.0.0) · [Tagged source](https://github.com/Amirh-Alipour/AnomalyForge/tree/fc5e23749aa1a826887bc7c61386300c7f1ebb01) · [Offline demo](https://github.com/Amirh-Alipour/AnomalyForge/blob/fc5e23749aa1a826887bc7c61386300c7f1ebb01/Demo.html)

The release expanded the baseline to four PCB families. Each family uses 32 healthy references and 100 calibration photos. The offline demo replays 802 VisA test images. The Python application can also score a new photograph.

| Measure | Result | Interpretation |
| --- | ---: | --- |
| Defective boards above the alert threshold | 321 / 400 | Image-level detection |
| Healthy boards above the alert threshold | 26 / 402 | False alarms |
| Peak inside the marked defect | 256 / 400 | Location at any score |

Run `python evaluate.py` in the tagged source to recount the stored results. For a full numerical replay, follow the [versioned instructions](https://github.com/Amirh-Alipour/AnomalyForge/blob/fc5e23749aa1a826887bc7c61386300c7f1ebb01/README.md). The [release audit](https://github.com/Amirh-Alipour/AnomalyForge/blob/fc5e23749aa1a826887bc7c61386300c7f1ebb01/results/audit.md) records why the tighter mask was rejected. The development process reused these images, so the results cannot establish performance at a new factory.

## 26 December 2026 · Initial baseline

The [first PCB1 implementation](https://github.com/Amirh-Alipour/AnomalyForge/commit/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8) paired a frozen ResNet-18 with local patch matching. Its [metrics](https://github.com/Amirh-Alipour/AnomalyForge/blob/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8/results/pcb1/metrics.json) cover one family. Comparing that number directly with the later four-family average would mix two different evaluation populations.
