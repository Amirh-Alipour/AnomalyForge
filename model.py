"""Fixed-view PCB inspection with frozen ResNet-18 patch matching."""

import base64
import io
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F
from torchvision.models import ResNet18_Weights, resnet18

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "bank"
BOX = {
    "pcb1": (4, 4, 42, 32),
    "pcb2": (4, 4, 42, 28),
    "pcb3": (6, 9, 44, 28),
    "pcb4": (9, 4, 41, 29),
}
SIZE = (384, 288)


def bounds(cat, size):
    w, h = size
    l, t, r, b = BOX[cat]
    return (l * w + 47) // 48, (t * h + 35) // 36, r * w // 48, b * h // 36


def view(cat, im):
    return (
        im.crop(bounds(cat, im.size))
        .convert("RGB")
        .resize(SIZE, Image.Resampling.BILINEAR)
    )


STRIPS = {
    "pcb1": [(0, 18, 100, 82), (29, 0, 71, 100)],
    "pcb2": [(0, 21, 100, 97), (26, 0, 68, 35)],
    "pcb3": [(10, 7, 82, 94), (0, 23, 20, 78), (70, 13, 100, 92)],
    "pcb4": [(8, 5, 100, 96), (0, 19, 29, 81)],
}


def support(cat):
    y, x = np.ogrid[: SIZE[1], : SIZE[0]]
    u, v = (x + 0.5) * 100 / SIZE[0], (y + 0.5) * 100 / SIZE[1]
    return np.logical_or.reduce(
        [(u >= l) & (u < r) & (v >= t) & (v < b) for l, t, r, b in STRIPS[cat]]
    )


def apply(cat, frame):
    a = np.array(frame)
    a[~support(cat)] = 128
    return Image.fromarray(a)


BODY = {
    "pcb1": (9, 28, 88, 70),
    "pcb2": (6, 33, 87, 86),
    "pcb3": (20, 22, 72, 78),
    "pcb4": (14, 17, 88, 80),
}


def route(cat, x, y, raw):
    """x and y are zero-based cell indices on the native-crop feature grid."""
    l, t, r, b = BODY[cat]
    u, v = 100 * (x + 0.5) / 48, 100 * (y + 0.5) / 36
    if raw == "alert" and not (l <= u < r and t <= v < b):
        return "edge_review"
    return raw


def encoder():
    net = resnet18(weights=ResNet18_Weights.DEFAULT).eval()
    return torch.nn.Sequential(*list(net.children())[:6]), net.layer3


def features(images, model, size=(384, 288)):
    x = (
        torch.from_numpy(
            np.stack(
                [
                    np.asarray(
                        im.convert("RGB").resize(size, Image.Resampling.BILINEAR)
                    )
                    for im in images
                ]
            )
        ).float()
        / 255
    )
    x = (x - torch.tensor([0.485, 0.456, 0.406])) / torch.tensor([0.229, 0.224, 0.225])
    a = model[0](x.permute(0, 3, 1, 2))
    b = model[1](a)

    def pool(t):
        return F.normalize(F.avg_pool2d(t, 3, 1, 1), dim=1)

    z = torch.cat(
        [
            pool(a),
            F.interpolate(
                pool(b), size=a.shape[-2:], mode="bilinear", align_corners=False
            ),
        ],
        1,
    )
    return F.normalize(z, dim=1).permute(2, 3, 0, 1).contiguous()


def maps(bank, q, budgets=(32,)):
    # At each location look one patch in each direction in every healthy reference.
    h, w, _n, _c = bank.shape
    p = F.pad(bank, (0, 0, 0, 0, 1, 1, 1, 1))
    best = None
    for i in range(3):
        for j in range(3):
            s = q @ p[i : i + h, j : j + w].transpose(-1, -2)
            best = s if best is None else torch.maximum(best, s)
    for k in budgets:
        distance = 1 - best[..., :k].amax(-1).permute(2, 0, 1)
        yield distance.clamp_min(0).numpy()


def score(m):
    return float(np.sort(m.ravel())[-5:].mean())


def trace(bank, query, distances, names):
    _h, w, _n, _ = bank.shape
    points = []
    for index in np.argsort(-distances.ravel(), kind="stable")[:5]:
        y, x = map(int, divmod(int(index), w))
        top, left = max(0, y - 1), max(0, x - 1)
        region = bank[top : y + 2, left : x + 2]
        sims = region @ query[y, x, 0]
        dy, dx, k = map(int, np.unravel_index(int(torch.argmax(sims)), sims.shape))
        similarity = float(sims[dy, dx, k])
        d = float(distances[y, x])
        if abs(1 - similarity - d) > 1e-5:
            raise ValueError("Reference mismatch")
        points.append(
            {
                "x": x,
                "y": y,
                "rx": left + dx,
                "ry": top + dy,
                "index": k,
                "reference": names[k],
                "similarity": similarity,
                "distance": d,
            }
        )
    return points


def encode(im):
    b = io.BytesIO()
    im.save(b, "PNG")
    return "data:image/png;base64," + base64.b64encode(b.getvalue()).decode()


def context(im, x, y):
    # Keep the center fixed, with dark padding at the image boundary.
    cx, cy = 8 * x + 4, 8 * y + 4
    return encode(im.crop((cx - 48, cy - 48, cx + 48, cy + 48)))


def overlay(a, t, photo):
    x = np.clip((a / t - 0.26) / 0.94, 0, 1)
    colors = np.array(
        [[20, 64, 147], [8, 218, 218], [253, 212, 91], [255, 71, 43], [232, 7, 73]]
    )
    rgb = np.stack(
        [np.interp(x, np.linspace(0, 1, 5), channel) for channel in colors.T], axis=-1
    )
    fill = Image.fromarray(rgb.astype("uint8")).resize(
        photo.size, Image.Resampling.BILINEAR
    )
    alpha = Image.fromarray((212 * np.minimum(1, x * 1.95)).astype("uint8")).resize(
        photo.size, Image.Resampling.BILINEAR
    )
    return Image.composite(fill, photo, alpha)


def make_bank(net, images):
    return torch.cat([features(images[i : i + 8], net) for i in range(0, 32, 8)], 2)


def action(value, cuts):
    if value > cuts["alert"]:
        return "alert"
    if value > cuts["review"]:
        return "review"
    return "below"


@lru_cache(maxsize=1)
def prepare_crop(cat):
    images = []
    for i in range(32):
        with Image.open(OUT / cat / f"{i:02}.png") as im:
            images.append(apply(cat, im.convert("RGB")))
    net = encoder()
    return net, make_bank(net, images), images


@torch.inference_mode()
def inspect_crop(cat, photo):
    net, bank, _ = prepare_crop(cat)
    frame = apply(cat, view(cat, photo))
    q = features([frame], net)
    a = next(maps(bank, q))[0]
    value = score(a)
    report = json.loads((OUT / cat / "config.json").read_text())
    cuts = report
    raw = action(value, cuts)
    y, x = divmod(int(a.argmax()), 48)
    decision = route(cat, x, y, raw)
    return (
        frame,
        a,
        {
            "board": cat,
            "method": "stencil",
            "box_pixels": bounds(cat, photo.size),
            "score": value,
            "threshold": cuts["alert"],
            "review_threshold": cuts["review"],
            "decision": decision,
            "raw_decision": raw,
            "flagged": decision == "alert",
            "requires_review": decision in ("edge_review", "review"),
            "points": trace(bank, q, a, report["references"]),
            "coordinates": "48x36 crop grid",
        },
    )
