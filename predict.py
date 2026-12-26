"""Score a new, aligned photograph locally with the shipped healthy references."""

import argparse
import json
from functools import lru_cache
from pathlib import Path

import numpy as np
import torch
from PIL import Image, ImageOps

from forge import ROOT, distance_map, encoder, features, score


@torch.inference_mode()
@lru_cache(maxsize=1)
def prepare(board):
    model = encoder()
    directory = ROOT / "references" / board
    refs = [Image.open(directory / f"{i:02}.png").convert("RGB") for i in range(32)]
    bank = torch.cat([features(refs[i : i + 8], model) for i in range(0, 32, 8)], dim=2)
    return model, bank


@torch.inference_mode()
def inspect_board(board, photo):
    model, bank = prepare(board)
    a = distance_map(bank, features([photo], model))[0]
    t = json.loads((ROOT / "results" / board / "metrics.json").read_text())["32"][
        "threshold"
    ]
    return a, {
        "board": board,
        "score": score(a),
        "threshold": t,
        "flagged": score(a) > t,
    }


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


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("board", choices=["pcb1"])
    p.add_argument("image", type=Path)
    p.add_argument("--out", type=Path, default=Path("inspection"))
    args = p.parse_args()
    torch.set_num_threads(2)
    photo = ImageOps.exif_transpose(Image.open(args.image)).convert("RGB")
    a, report = inspect_board(args.board, photo)
    args.out.mkdir(parents=True, exist_ok=True)
    np.save(args.out / "distance.npy", a)
    preview = overlay(a, report["threshold"], photo)
    preview.thumbnail((700, 540))
    preview.save(args.out / "overlay.jpg", quality=92)
    (args.out / "report.json").write_text(json.dumps(report, indent=2))
    print(report)
