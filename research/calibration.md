# Why can the same PCB2 detector give very different recall?

The release sets a raw alert threshold from 100 healthy images per family. At the default PCB2 threshold, 77 of 100 defective images trigger alerts. Would that count hold if the calibration sample changed?

## A check using the stored scores

Codex ran this sensitivity analysis using the released reference bank and test scores. For each family, draw 100 of its calibration scores with replacement 10,000 times. In each draw take the 96th smallest score and count the test images strictly above it. The random generator uses seed 707. Run `python -m research.calibration` with the repository's pinned NumPy version.

Each cell gives the 2.5th, 50th and 97.5th percentiles across draws. All four families have 100 defective images. The healthy denominators in order are 100, 100, 101 and 101. Totals use the sum within each draw before taking percentiles.

| Family | P95 | Detected | False alarms |
|---|---|---|---|
| pcb1 | 0.10345 / 0.12075 / 0.14251 | 62 / 73 / 91 | 5 / 9 / 17 |
| pcb2 | 0.11835 / 0.13013 / 0.21974 | 26 / 77 / 80 | 0 / 4 / 8 |
| pcb3 | 0.11967 / 0.13543 / 0.14954 | 62 / 73 / 86 | 3 / 8 / 12 |
| pcb4 | 0.10674 / 0.13150 / 0.18174 | 81 / 98 / 99 | 0 / 5 / 10 |
| Total | — | 268 / 319 / 342 | 17 / 26 / 37 |

The upper tail of [PCB2 calibration scores](../bank/pcb2/calibration.csv) explains the wide range. Sort the records by score. The 96th image, 0975.JPG, scores about 0.13013. The next three score about 0.13412, 0.16811 and 0.21974. A few repeated high scores can put the cutoff on the last of those values. Only 26 defective images clear that threshold.

The percentile ranges describe variation under photo-level resampling of this particular set. Repeated views of the same board may be dependent. The analysis holds the reference images fixed, uses the same test photos in every draw and cannot estimate performance at another factory.

## What would change the recommendation?

Keep the released cutoffs for comparability. Before changing the calibration rule, collect healthy captures grouped by board and session, reserve separate defective and healthy evaluation groups, and specify a false-alarm budget. Compare sensitivity to new sessions and new reference banks separately. Removing high-scoring healthy photos just because they move P95 would hide an important source of variation.
