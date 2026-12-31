"""Loopback-only inspection UI. Photos stay in memory."""

import base64
import io
import json
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Lock

import torch
from PIL import Image, ImageOps

from intake import check
from model import ROOT, context, inspect_crop, overlay, prepare_crop

HOST = "127.0.0.1:8765"
LOCK = Lock()
LIMIT = 10 * 1024 * 1024


def decode(raw):
    with Image.open(io.BytesIO(raw), formats=("JPEG", "PNG")) as im:
        if (
            im.width * im.height > 12000000
            or min(im.size) < 48
            or getattr(im, "n_frames", 1) != 1
        ):
            raise ValueError("dimensions")
        return ImageOps.exif_transpose(im).convert("RGB")


def jpeg(im):
    copy = im.copy()
    copy.thumbnail((960, 720))
    buf = io.BytesIO()
    copy.save(buf, "JPEG", quality=92)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


class Handler(BaseHTTPRequestHandler):
    def send(self, data, kind="application/json", status=200):
        body = json.dumps(data).encode() if kind == "application/json" else data
        self.send_response(status)
        self.send_header("Content-Type", kind)
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.headers.get("Host") != HOST:
            return self.send_error(403)
        if self.path == "/":
            return self.send(
                (ROOT / "web/local.html")
                .read_text()
                .replace("<!--TRACE-->", (ROOT / "web/trace.html").read_text())
                .encode(),
                "text/html; charset=utf-8",
            )
        if self.path == "/style.css":
            return self.send((ROOT / "web/style.css").read_bytes(), "text/css")
        return self.send_error(404)

    def do_POST(self):
        if (
            self.headers.get("Host") != HOST
            or self.headers.get("Origin") != "http://" + HOST
        ):
            return self.send_error(403)
        if self.path not in ["/pcb1", "/pcb2", "/pcb3", "/pcb4"]:
            return self.send_error(404)
        try:
            n = int(self.headers.get("Content-Length", 0))
            if not 0 < n <= LIMIT:
                raise ValueError()
            im = decode(self.rfile.read(n))
        except (ValueError, OSError, Image.DecompressionBombError, SyntaxError):
            return self.send(
                {
                    "error": "Use one readable JPEG or PNG, up to 10 MiB and 12 MP, at least 48 px per side."
                },
                status=400,
            )
        cat = self.path[1:]
        try:
            with LOCK:
                start = time.perf_counter()
                quality = check(cat, im)
                if not quality["valid"]:
                    return self.send(
                        {
                            "error": "Input requires manual review. "
                            + " ".join(quality["reasons"]),
                            "quality": quality,
                        },
                        status=422,
                    )
                frame, a, report = inspect_crop(cat, im)
                refs = prepare_crop(cat)[2]
                matches = [
                    [
                        context(frame, p["x"], p["y"]),
                        context(refs[p["index"]], p["rx"], p["ry"]),
                    ]
                    for p in report["points"]
                ]
                report.update(
                    seconds=round(time.perf_counter() - start, 3),
                    seed=707,
                    quality=quality,
                    references=32,
                    model="ResNet-18",
                )
            self.send(
                {
                    "report": report,
                    "crops": matches,
                    "original": jpeg(im),
                    "photo": jpeg(frame),
                    "heat": jpeg(overlay(a, report["threshold"], frame)),
                }
            )
        except (OSError, RuntimeError, ValueError) as e:
            print(e, flush=True)
            self.send(
                {
                    "error": "Inference failed. Check terminal, weights and reference files."
                },
                status=500,
            )


if __name__ == "__main__":
    torch.set_num_threads(2)
    print("Open http://" + HOST, flush=True)
    ThreadingHTTPServer(("127.0.0.1", 8765), Handler).serve_forever()
