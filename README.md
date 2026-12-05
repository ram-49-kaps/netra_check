# DR Screening API

A FastAPI service that wraps the trained diabetic retinopathy ensemble (ConvNeXt-Tiny + ResNet50 + ViT-Base, seed 42).
You upload one colour fundus photo and get back a referral recommendation, a risk score and a GradCAM heatmap.

> **Screening aid only. Not a diagnosis.**

> ✅ **Parity verified:** on the 5 reference images, the API matches the training notebook's fp32 outputs to within 1.5e-6.
> That is far inside the 1e-3 tolerance, and all referral decisions match (see [Tests](#tests)).

## Clone with model weights

Install [Git LFS](https://git-lfs.com/) before cloning. The three model weights
(about 526 MiB total) are tracked with Git LFS in `dr_models/`.

```bash
git lfs install
git clone https://github.com/ram-49-kaps/netra_check.git
cd netra_check
git lfs pull
```

For an existing clone, run `git pull` and `git lfs pull` from the repository.
Run `git lfs ls-files` to check the tracked models. The backend needs the actual
weights, not the small LFS pointer files. Deployment servers and CI jobs must
also fetch LFS files before starting the backend; mount `dr_models/` into the
Docker container as shown below.

## Run locally

```powershell
pip install torch==2.5.1 torchvision==0.20.1 --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements-dev.txt
uvicorn app.main:app --port 8000 --no-access-log
```

Weights are read from `./dr_models/` by default (`DR_MODEL_DIR` overrides this). Startup loads all three models once, in about 3–15 s.

* Swagger UI / OpenAPI for the frontend: <http://localhost:8000/docs>, raw spec at `/openapi.json`.

## Run with Docker

```powershell
docker build -t dr-api .
docker run --rm -p 8000:8000 -v ${PWD}/dr_models:/models:ro -e DR_CORS_ORIGINS=http://localhost:5173 dr-api
```

## Example requests

```bash
curl http://localhost:8000/health
# {"status":"ok","model_version":"ensemble-s42-v1"}

curl -F "image=@fundus.jpg;type=image/jpeg" http://localhost:8000/predict
curl -F "image=@fundus.jpg;type=image/jpeg" "http://localhost:8000/predict?heatmap=false"   # ~1.4 s faster
```

Example response (heatmap shortened):

```json
{
  "referable": false,
  "risk": 0.0104,
  "cutoff": 0.416,
  "grade_probabilities": [0.9115, 0.0782, 0.0061, 0.0021, 0.0022],
  "predicted_grade": 0,
  "heatmap_png_base64": "iVBORw0KGgo...",
  "image_quality_ok": true,
  "warnings": [],
  "model_version": "ensemble-s42-v1",
  "disclaimer": "Screening aid only. Not a diagnosis."
}
```

Errors always have the shape `{"error": {"code": "...", "message": "..."}}`:

| HTTP | code | when |
|---|---|---|
| 400 | `corrupt_image` | empty, truncated or undecodable JPEG/PNG |
| 400 | `image_too_small` | shorter side < 256 px |
| 413 | `file_too_large` | upload > 10 MB |
| 413 | `image_dimensions_too_large` | > 50 megapixels (decompression-bomb guard) |
| 415 | `unsupported_file_type` | not a JPEG or PNG (GIF, text, random bytes…) |
| 422 | `invalid_request` | no `image` form field |
| 503 | `not_ready` | models still loading |

### Notes for the frontend

* If `image_quality_ok` is `false`, show the `warnings` and ask for a retake. **Don't present the result as a finding.** The numbers are still returned so they can be logged for QA, but they are not reliable.
* Grayscale photos are accepted, but they are always flagged `image_quality_ok=false`.
* The heatmap is a 512×512 PNG: a jet colormap at alpha 0.45 over the cropped photo (no CLAHE). Red means the region pushed the model towards *refer*.
  It comes from ConvNeXt-Tiny only, not the whole ensemble. Outside the retina the map is zero, so that area shows as a dark-blue tint.
* JPEG uploads can shift scores very slightly compared with the PNGs the models were trained on. That is expected.

## How a prediction is computed

1. Decode, apply the EXIF rotation, convert to RGB (alpha is composited on black).
2. Run the quality check ([app/quality.py](app/quality.py)): retina-field fraction, brightness, red/blue ratio and saturation (is it a colour fundus?), and Laplacian sharpness.
3. Preprocess, exactly as in training ([app/preprocessing.py](app/preprocessing.py)):
   * `crop_retina`: bounding box of pixels whose channel mean is > 10, applied only if there are more than 500 such pixels. The crop is not forced square.
   * Resize to 512×512 with `INTER_AREA` (a plain squash).
   * CLAHE (clip 2.0, 8×8 tiles) on the LAB L channel.
   * `(x − [123.675, 116.28, 103.53]) / [58.395, 57.12, 57.375]` on 0–255 values, CHW, float32.
4. Softmax each of the 3 models' logits, then average the three probability vectors. `risk = P2+P3+P4`, `referable = risk >= 0.416`.
5. Optionally, GradCAM on ConvNeXt `stages[3]` (library defaults, fp32), explaining the referral margin `logsumexp(z[2:]) − logsumexp(z[:2])`.
   The map is multiplied by a retina mask (enhanced image, R+G+B > 60), min-max normalised, then overlaid on the non-enhanced photo.

Models, built as in training ([app/models.py](app/models.py)):
* ConvNeXt: timm `convnext_tiny`
* ResNet50: torchvision `resnet50` with `fc = Linear(2048, 5)`
* ViT: timm `vit_base_patch16_224.augreg_in21k_ft_in1k` with `img_size=512`

All use `num_classes=5`, and the state_dicts load with `strict=True`.

## Configuration (environment variables)

| var | default | |
|---|---|---|
| `DR_MODEL_DIR` | `./dr_models` | also reads `model_version`/`cutoff` from `config.json` there |
| `DR_MODEL_VERSION` | `ensemble-s42-v1` | |
| `DR_CUTOFF` | `0.416` | fixed on validation for ≥95 % sensitivity. **Do not change.** The unrounded value in `tests/fixtures/expected.json` is 0.41564; the decision (2026-12-03) was to keep the specified 0.416. |
| `DR_CORS_ORIGINS` | *(none)* | comma-separated, e.g. `https://app.example.org,http://localhost:5173` |
| `DR_PREPROCESSING_VERIFIED` | `true` | set `false` to add an "unvalidated" warning to every response (for example, while changing preprocessing) |
| `DR_MAX_UPLOAD_BYTES` | `10485760` | |
| `DR_MIN_IMAGE_SIDE` | `256` | |
| `DR_MAX_IMAGE_PIXELS` | `50000000` | |
| `DR_TORCH_THREADS` | `0` (auto) | |
| `DR_Q_MIN_*` | see [app/config.py](app/config.py) | quality thresholds. **Uncalibrated:** tune on real field photos |

## Privacy

Images are processed in memory only. Nothing is written to disk, and image content, filenames and results are never logged.
Run uvicorn with `--no-access-log` (the Docker image does this) so client IPs aren't logged either.

## Tests

```powershell
python -m pytest -q
```

* `tests/test_preprocessing.py`: the notebook's preprocessing code is copied verbatim, and the API's tensor must be bit-identical to it. Also checks the crop rules (500-pixel rule, threshold, bounding box), that PIL PNG decoding equals `cv2.imread`, the GradCAM target, and the mask/min-max step.
* `tests/test_api.py`: response contract, heatmap on/off, scores unaffected by GradCAM, CORS, OpenAPI.
* `tests/test_edge_cases.py`: missing field, empty, corrupt/truncated, random bytes, text, GIF, >10 MB, 81-MP pixel bomb, too small, grayscale (L and RGB), black, dark, blurry, not-a-retina, EXIF rotation.
* `tests/test_parity.py`: **requirement 1.** Probabilities and risk must match within 1e-3. The referral decision must match exactly, unless the reference risk is within 0.001 of the cutoff.
  The reference data is in `tests/fixtures/` (5 PNGs plus `expected.json`, from the notebook in fp32). Results on 2026-12-03:

  | image | true grade | notebook risk | API risk | max \|Δp\| | referable |
  |---|---|---|---|---|---|
  | img1_e12f9f19d1be | 0 | 0.000012 | 0.000012 | 1.2e-7 | no / no |
  | img2_a505981d1cab | 2 | 0.935011 | 0.935011 | 1.2e-6 | yes / yes |
  | img3_7a6e384a0846 | 3 | 0.997560 | 0.997560 | 1.2e-6 | yes / yes |
  | img4_3ac3fbfca7d4 | 4 | 0.999905 | 0.999905 | 2.1e-7 | yes / yes |
  | img5_ae8472f8d310 | 1 | 0.410529 | 0.410530 | 1.5e-6 | no / no |

  To regenerate `expected.json` from the notebook:

    ```python
    import json
    rows = [{"file": fname, "risk": float(p[2:].sum()), "grade_probabilities": [float(v) for v in p],
             "referable": bool(p[2:].sum() >= 0.416)} for fname, p in zip(files, ensemble_probs)]
    json.dump(rows, open("expected.json", "w"), indent=2)
    ```

## Latency (CPU)

`python -m scripts.benchmark [image.jpg] --runs 20` runs in-process and covers the whole request apart from network transfer.

Measured on an Intel Core 10th-gen (Comet Lake, 8 cores / 16 threads), torch 2.5.1, 8 threads, 1024×1024 JPEG input:

| | median | p90 |
|---|---|---|
| `/predict?heatmap=false` | **1.7 s** | 1.8 s |
| `/predict` (with heatmap) | **3.1 s** | 3.4 s |

Model load at startup takes 3–15 s (the first load from a cold disk is slower).
Requests are serialised with a lock, because GradCAM hooks a shared model. For throughput, run several workers or replicas; each one uses about 2 GB of RAM.
