# From a high score to an inspection decision

Amirhossein Alipour designed the inspection workflow around two separate checks. How unusual is the photograph, and where did the model respond most strongly? His [design note](https://github.com/Amirh-Alipour/AnomalyForge/blob/eff0a5a3fca65a416784a89d30dcb160448e272e/README.md#design-and-development) describes the division of work. The following retrospective links the decisions to the files that record them.

## Why show the peak as well as the score?

The [PCB1 baseline](https://github.com/Amirh-Alipour/AnomalyForge/blob/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8/README.md) already recorded a peak hit. Its motivating example was a missing sensor. The [follow-up account](https://github.com/Amirh-Alipour/AnomalyForge/commit/a9681a4a787cd14843a612b6890fb77590d6a086) describes a second response above the board in the same photograph. Checking whether each peak fell on an annotated defect made that concern measurable. A peak outside the mask does not identify the cause of the alert.

Two cases illustrate why the distinction matters. Open **Small miss** in the [demo](../Demo.html) to see PCB1 015. The release moved the peak onto the defect, but the score still fell below both cutoffs. On PCB1 005, a bent lead, both versions raised a raw alert. Only the baseline peak landed on the defect. The released app sent the image for edge review.

## Which predictions changed between versions?

The [baseline scores](https://github.com/Amirh-Alipour/AnomalyForge/blob/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8/results/pcb1/scores.csv) and [release scores](https://github.com/Amirh-Alipour/AnomalyForge/blob/fc5e23749aa1a826887bc7c61386300c7f1ebb01/results/test.csv) contain the same 200 PCB1 test paths. Each version uses its own strict P95. “Gained” means only the release counted the image. A gained alert on a healthy image is a new false alarm.

| PCB1 outcome | Both | Gained | Lost | Neither |
|---|---:|---:|---:|---:|
| Raw alert on a defect | 22 | 51 | 0 | 27 |
| Raw alert on a small defect (subset) | 5 | 40 | 0 | 22 |
| Raw alert on a healthy image | 2 | 7 | 4 | 87 |
| Peak inside the mask at any score | 35 | 22 | 10 | 33 |

Run `python -m research.history` in a full Git clone to reproduce this table and list all ten lost peak hits. The script joins by path, checks labels and uses the archived peak flags. It uses the release definition of small for both versions.

The two banks share zero reference paths. Calibration changed from 60 to 100 photos and P95 moved from 0.193987 to 0.120755. These changes prevent attribution of the 51 extra detections to any one design choice. The [paired study protocol](protocol.md) fixes the image IDs to investigate preprocessing.

## Why leave some background visible?

A more restrictive filter around the pins reduced the number of healthy images needing action under a synthetic faint spot from 158 to 36 out of 200. Eight previously detected bent leads fell below the alert threshold. The [release audit](../results/audit.md#alternative-rejected-at-release) records the rejected filter and identifies all eight cases. The released detector kept clearance around the pins. The original experimental filter and interference replay are unavailable. The new study compares the released stencil with an unmasked crop.

## What happens to the 321 raw alerts on defective boards?

The [test added in 8ac2575](https://github.com/Amirh-Alipour/AnomalyForge/commit/8ac257528488f06d93cc374427d51eb621fac661) preserves two denominators. Counting outside-mask peaks gives 110/321 before routing and 29/174 for direct alerts. The remaining 147 raw alerts include 108 edge reviews and 39 withheld inputs. The images retained for direct alerts are a different group. [Issue #1](https://github.com/Amirh-Alipour/AnomalyForge/issues/1) asks how that selection varies by family. Run `python evaluate.py --by-family` to inspect the result.

### What does the regression test catch?

A quick way to see the value of Alipour's [follow-up commit](https://github.com/Amirh-Alipour/AnomalyForge/commit/8ac257528488f06d93cc374427d51eb621fac661) is to simulate a reporting error. PCB1 images 061 and 070 both show a melt defect and both cross P95. Their peaks land on opposite sides of their respective annotation boundaries. The app sends 061 for edge review and 070 straight to an inspector.

Swap only the two destinations in memory. Every value in the release summary stays the same, including the number of direct alerts. The number of outside-mask peaks among direct alerts changes from 29 to 30. The assertion in the follow-up commit catches this one-image discrepancy.

<details>
<summary>Reproduce the simulated error with standard Python</summary>

Run from the repository root. The example leaves the published CSV untouched.

~~~python
from evaluate import family_report, metrics, records

rows = records()
before = metrics(rows)

def direct_misses():
    return sum(group["direct"]["outside_mask"] for group in family_report(rows).values())

by_image = {r["image"]: r for r in rows}
a = by_image["pcb1/Data/Images/Anomaly/061.JPG"]
b = by_image["pcb1/Data/Images/Anomaly/070.JPG"]
assert direct_misses() == 29
a["live"], b["live"] = b["live"], a["live"]
assert metrics(rows) == before
assert direct_misses() == 30
~~~

</details>

## Development record

| Work | Record |
|---|---|
| Inspection design, four-family release and analysis of peak misses | Alipour describes the workflow in the design note. The [release commit](https://github.com/Amirh-Alipour/AnomalyForge/commit/fc5e23749aa1a826887bc7c61386300c7f1ebb01) and the [denominator test](../tests/test_release.py#L66) are recorded under his name. The release used AI assistance for code, UI and documentation. |
| Initial matcher and family reporting | Codex implemented the [first matcher](https://github.com/Amirh-Alipour/AnomalyForge/blob/abe9ce5a838cdd5a5c53a77377cf3f98a05810f8/forge.py) and the [family report and initial CI checks](https://github.com/Amirh-Alipour/AnomalyForge/pull/2). |
| Follow-up research | Codex prepared this retrospective, compared the archived records, designed and ran the preprocessing study, and added the research scripts and matching tests. |
