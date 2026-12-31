# How much does cropping explain?

Codex designed this extension after a PCB1 pilot in a review of [eff0a5a](https://github.com/Amirh-Alipour/AnomalyForge/tree/eff0a5a). The pilot found 57, 71 and 73 raw detections per 100 defects for full frame, crop and crop with the released stencil. PCB1 informed the question. All four families have already been used during development, including the released scores. This is an internal comparison.

## Prediction before running the other three comparisons

For **each** of PCB2, PCB3 and PCB4, the increase in small defects detected from full frame to crop will exceed the increase from crop to stencil. For each family compute the signed differences in counts on the same images. A tie or reversal in any one family contradicts the prediction. Report the three results separately even if the pooled count looks favorable.

## Fixed design

- Use the original VisA files named in the release. Freeze each family's 32 reference IDs, 100 healthy calibration IDs and test IDs. Keep the released small-defect flag (mask area under 0.25% of the image).
- Compare full RGB resized to 384 × 288, the released crop resized to that size, and that crop with the released margin mask. Apply the same treatment to references and queries. Keep the network, local matching and top-five rule fixed. No new mask tuning.
- Rebuild the bank and calibrate each condition separately. Raw alerts require a score strictly above the 96th smallest calibration score. Report false alarms alongside detections because the realized false alarm rates can differ. Include images the app would withhold.
- For each step count gains and losses by image. Also report total detections and peak hits at any score. Map the winning cell center back to the original mask. Verify released stencil scores within 1e-5, raw decisions and peak hits against the archived records. Stop on a mismatch.
- Do not select a production setting from this comparison. A change in the number of detected defects may reflect the new threshold as well as the change in image content. Images may share physical boards.
