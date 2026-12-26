# AnomalyForge

**Can a detector find a missing component after seeing only healthy boards?**

This first experiment uses a frozen ResNet-18 and 32 healthy references from the VisA PCB1 family. The missing transducer on the left of sample A046 produces a strong response. The smaller response near the bottom edge illustrates why a hot patch needs visual review.

| Input · VisA PCB1 A046 | Patch distance overlay |
|:---:|:---:|
| ![Board with its left transducer missing](samples/pcb1-A046.JPG) | ![High distances around the missing transducer](samples/overlay.jpg) |

## Run one inspection

Use Python 3.12 in a clean virtual environment. The first run downloads about 45 MB of ImageNet weights via Torchvision. The reference images are included. CPU inference needs no GPU or full dataset download.

~~~sh
python -m pip install torch==2.6.0 torchvision==0.21.0 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python predict.py pcb1 samples/pcb1-A046.JPG
~~~

Look in `inspection/` for the overlay, the raw distance grid and the JSON decision. Expect a score near **0.37217**, above the **0.19399** threshold. Use an aligned image of the same board and view for another inspection.

## Recheck the trade-off

Run these commands with standard Python to audit the [published scores](results/pcb1/scores.csv). This recomputes metrics without rerunning the encoder.

~~~sh
python evaluate.py
python -m unittest -v
~~~

The detector ranked 100 defective and 100 healthy test images with **0.8689 AUROC**. The cutoffs come from 60 separate healthy calibration images. Lowering the threshold caught more defects and raised more false alarms.

| Healthy percentile | Defects caught / 100 | False alarms / 100 |
|---|---:|---:|
| P95 · default | 22 | 6 |
| P90 | 54 | 8 |
| P80 | 80 | 18 |

These results cover one family and one reference draw. At the default cutoff, the detector missed 78 defects. The image above is a selected success. A low score cannot certify a good board.

## Method

1. Shuffle the healthy PCB1 training rows from the [official one-class split](https://github.com/amazon-science/spot-diff/blob/main/split_csv/1cls.csv) using NumPy default_rng with seed 19. Take the first 32 as [references](results/pcb1/references.txt) and the last 60 for calibration.
2. Resize to 384 × 288 and extract pooled layer2 and layer3 features on a 48 × 36 grid. The ImageNet backbone stays frozen.
3. For each cell, search the corresponding 3 × 3 neighborhood across the references for the closest match by cosine distance. Average the five largest distances.
4. Flag scores strictly above the calibration percentile using the higher order statistic. These distances are not probabilities.

The next research question is whether finer image detail improves detection of small defects at a comparable false alarm rate.

## Attribution

PCB images and annotations from [VisA](https://github.com/amazon-science/spot-diff), Yang Zou, Jongheon Jeong, Latha Pemula, Dongqing Zhang and Onkar Dabeer, ECCV 2022, [CC BY 4.0](LICENSE-DATASET). Reference PNGs are resized. A046 is supplied with a generated overlay. The model uses [Torchvision ResNet-18](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.resnet18.html). Weights are downloaded separately.

## License

The project code is distributed under the [MIT License](LICENSE). VisA images and annotations remain under [CC BY 4.0](LICENSE-DATASET).
