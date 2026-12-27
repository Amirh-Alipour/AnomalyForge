"""Conservative intake for a fixed camera. Evaluate independently of anomaly metrics."""

from functools import lru_cache

import numpy as np
from PIL import Image

from model import BOX, OUT, view

# Native camera dimensions from healthy training references, independent of labels.
CAMERA = {
    "pcb1": (1404, 1070),
    "pcb2": (1404, 1070),
    "pcb3": (1562, 960),
    "pcb4": (1358, 1104),
}


def unit(a):
    x = a.reshape(len(a), -1).astype(np.float32)
    x -= x.mean(axis=1, keepdims=True)
    return x / np.maximum(np.linalg.norm(x, axis=1, keepdims=True), 1e-8)


def thumbnail(im):
    return np.asarray(im.resize((48, 36)), dtype=np.float32)


@lru_cache(maxsize=4)
def templates(cat):
    vectors = []
    for i in range(32):
        with Image.open(OUT / cat / f"{i:02}.png") as im:
            vectors.append(thumbnail(im.convert("RGB")))
    stack = np.stack(vectors)
    return unit(stack), unit(stack[:, 5:-5, 5:-5].mean(axis=-1))


def common_view(cat, frame):
    # Both sides of the ultrasonic sensor use the same camera. Compare the
    # identical physical field, without looking outside either crop.
    if cat == "pcb1":
        frame = frame.crop((0, 0, 384, round(288 * 24 / 28)))
    return thumbnail(frame)


@lru_cache(maxsize=2)
def side_bank(cat):
    samples = []
    for i in range(32):
        with Image.open(OUT / cat / f"{i:02}.png") as im:
            samples.append(common_view(cat, im))
    return unit(np.stack(samples))


def check(cat, photo):
    errors = []
    w, h = CAMERA[cat]
    if (
        min(photo.size) < 240
        or photo.width < 320
        or abs(photo.width * h / (photo.height * w) - 1) > 0.05
    ):
        return {
            "valid": False,
            "reasons": [
                "Expected an aligned photograph at least 320 × 240 and within 5% of the reference aspect ratio."
            ],
        }
    frame = view(cat, photo)
    pixels = np.asarray(frame.convert("L"), dtype=np.float32)
    detail = float(np.mean([np.abs(np.diff(pixels, axis=i)).mean() for i in (0, 1)]))
    small = thumbnail(frame)
    v = unit(small[None])[0]
    scores = {c: float((templates(c)[0] @ v).max()) for c in BOX}
    similarity = scores[cat]
    if not 20 <= pixels.mean() <= 235 or pixels.std() < 12:
        errors.append("Check lighting and contrast.")
    if detail < 1.5:
        errors.append("Check focus and image detail.")
    if cat in ("pcb1", "pcb2"):
        shared = unit(common_view(cat, frame)[None])[0]
        scores = {c: float((side_bank(c) @ shared).max()) for c in ("pcb1", "pcb2")}
    if similarity < 0.40 or max(scores, key=scores.get) != cat:
        errors.append("Check board family, position and view.")
    # Compare translations using only the selected crop. A strong match far from
    # zero is grounds to withhold a result, never to silently realign the image.
    windows = np.lib.stride_tricks.sliding_window_view(small.mean(axis=2), (26, 38))
    corr = (unit(windows.reshape(121, 26, 38)) @ templates(cat)[1].T).max(axis=1)
    j, i = divmod(int(corr.argmax()), 11)
    if max(abs(j - 5), abs(i - 5)) >= 3 and max(corr) > corr[60] + 0.04:
        errors.append("Large displacement. Reposition the board.")
    return {
        "valid": not errors,
        "reasons": errors,
        "similarity": similarity,
        "detail": detail,
        "grid_shift": [i - 5, j - 5],
    }
