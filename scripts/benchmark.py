"""Measure /predict latency on CPU, with and without the heatmap.

Usage:  python -m scripts.benchmark [image.jpg] [--runs 20]
Uses a synthetic fundus if no image is given. Runs in-process (TestClient),
so numbers include decoding, validation, quality check, preprocessing,
3-model inference, GradCAM and JSON encoding, but not network transfer.
"""
import argparse
import os
import platform
import statistics
import time
from pathlib import Path

import torch
from fastapi.testclient import TestClient

os.environ.setdefault("CUDA_VISIBLE_DEVICES", "")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("image", nargs="?")
    ap.add_argument("--runs", type=int, default=20)
    args = ap.parse_args()

    if args.image:
        data, name = Path(args.image).read_bytes(), Path(args.image).name
    else:
        from tests.conftest import encode, synthetic_fundus
        data, name = encode(synthetic_fundus(), quality=95), "synthetic.jpg"

    from app.main import app

    t0 = time.perf_counter()
    with TestClient(app) as c:
        print(f"startup (model load): {time.perf_counter() - t0:.1f} s")
        print(f"cpu: {platform.processor() or platform.machine()} | torch threads: {torch.get_num_threads()}")
        for heatmap in ("false", "true"):
            for _ in range(3):  # warm-up
                c.post("/predict", files={"image": (name, data, "image/jpeg")}, params={"heatmap": heatmap})
            times = []
            for _ in range(args.runs):
                t = time.perf_counter()
                r = c.post("/predict", files={"image": (name, data, "image/jpeg")}, params={"heatmap": heatmap})
                times.append((time.perf_counter() - t) * 1000)
                assert r.status_code == 200
            times.sort()
            p90 = times[int(0.9 * (len(times) - 1))]
            print(f"heatmap={heatmap:5s}  median {statistics.median(times):7.0f} ms   "
                  f"p90 {p90:7.0f} ms   min {times[0]:7.0f} ms   (n={args.runs})")


if __name__ == "__main__":
    main()
