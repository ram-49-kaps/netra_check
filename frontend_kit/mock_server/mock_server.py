"""Mock of the DR screening API for frontend development.

Serves the same endpoints, fields and error format as the real API, using
responses recorded from the real models (../examples/). No ML models needed.

Run:   pip install fastapi uvicorn python-multipart
       uvicorn mock_server:app --port 8000          (from this folder)

Which response you get for POST /predict:
  1. ?scenario=<name>  -> that recorded example, e.g. scenario=quality_fail_blurry
                          or scenario=error_413_file_too_large (see GET /mock/scenarios)
  2. a file from ../sample_images/ -> the real recorded answer for that file
  3. any other JPEG/PNG -> cycles referable, not_referable, borderline, quality_fail
  4. anything that is not JPEG/PNG -> 415 error; over 10 MB -> 413 error
Responses are delayed by MOCK_DELAY_S seconds (default 3) to mimic real CPU latency.
The response header X-Mock-Scenario says which example was returned.
"""
import asyncio
import copy
import itertools
import json
import os
from pathlib import Path

from fastapi import FastAPI, File, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

EXAMPLES = {p.stem: json.loads(p.read_text()) for p in (Path(__file__).parent.parent / "examples").glob("*.json")}
BY_FILENAME = {
    "img1_e12f9f19d1be.png": "not_referable",
    "img2_a505981d1cab.png": "referable",
    "img3_7a6e384a0846.png": "referable_grade3_sample",
    "img4_3ac3fbfca7d4.png": "referable_grade4_sample",
    "img5_ae8472f8d310.png": "borderline_not_referable",
    "bad_blurry.jpg": "quality_fail_blurry",
    "bad_dark.jpg": "quality_fail_dark",
    "bad_not_a_retina.jpg": "quality_fail_not_retina",
    "bad_too_small.jpg": "error_400_too_small",
    "bad_not_an_image.txt": "error_415_not_an_image",
}
CYCLE = itertools.cycle(["referable", "not_referable", "borderline_not_referable", "quality_fail_blurry"])
DELAY = float(os.getenv("MOCK_DELAY_S", "3"))
MAX_BYTES = 10 * 1024 * 1024

app = FastAPI(title="DR Screening API (MOCK)", description="Recorded responses; see mock_server.py docstring.")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


def reply(name: str, heatmap: bool = True):
    ex = copy.deepcopy(EXAMPLES[name])
    body = ex["body"]
    if not heatmap and "heatmap_png_base64" in body:
        body["heatmap_png_base64"] = None
    return JSONResponse(body, status_code=ex["http_status"], headers={"X-Mock-Scenario": name})


@app.get("/health")
def health():
    return reply("health")


@app.get("/mock/scenarios")
def scenarios():
    return sorted(k for k in EXAMPLES if k != "health")


@app.post("/predict")
async def predict(image: UploadFile = File(None), heatmap: bool = Query(True), scenario: str | None = Query(None)):
    await asyncio.sleep(DELAY)
    if scenario:
        if scenario not in EXAMPLES:
            return JSONResponse({"error": {"code": "unknown_scenario", "message": f"Try one of {scenarios()}"}}, 400)
        return reply(scenario, heatmap)
    if image is None:
        return reply("error_422_missing_field")
    data = await image.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        return reply("error_413_file_too_large")
    if image.filename in BY_FILENAME:
        return reply(BY_FILENAME[image.filename], heatmap)
    if not (data[:3] == b"\xff\xd8\xff" or data[:8] == b"\x89PNG\r\n\x1a\n"):
        return reply("error_415_not_an_image")
    return reply(next(CYCLE), heatmap)
