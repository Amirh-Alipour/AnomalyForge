"""Location-aware patch matching for VisA boards. CPU inference only."""

from pathlib import Path

import numpy as np
import torch
from PIL import Image
from torch.nn import functional as F
from torchvision.models import ResNet18_Weights, resnet18

ROOT = Path(__file__).resolve().parent


def encoder():
    net = resnet18(weights=ResNet18_Weights.DEFAULT).eval()
    return torch.nn.Sequential(*list(net.children())[:6]), net.layer3


def features(images, model):
    x = (
        torch.from_numpy(
            np.stack(
                [
                    np.asarray(
                        im.convert("RGB").resize((384, 288), Image.Resampling.BILINEAR)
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


def distance_map(bank, q):
    # At each location look one patch in each direction in every healthy reference.
    h, w, _n, _c = bank.shape
    p = F.pad(bank, (0, 0, 0, 0, 1, 1, 1, 1))
    best = None
    for i in range(3):
        for j in range(3):
            s = q @ p[i : i + h, j : j + w].transpose(-1, -2)
            best = s if best is None else torch.maximum(best, s)
    distance = 1 - best.amax(-1).permute(2, 0, 1)
    return distance.clamp_min(0).numpy()


def score(m):
    return float(np.sort(m.ravel())[-5:].mean())
