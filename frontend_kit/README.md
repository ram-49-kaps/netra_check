# Frontend kit for the DR Screening API

Everything here helps you build the frontend without the ML models running. The task, the API contract and the UI rules are in the prompt that came with this zip. The real backend is the rest of this project (see `../README.md`).

| Folder | Contents |
|---|---|
| `api/openapi.json` | Full OpenAPI 3 spec of the real API (also live at `<api>/docs`) |
| `examples/` | Real responses recorded from the real models: every success and error case |
| `sample_images/` | `img1`–`img5`: real fundus photos with known results. `bad_*`: inputs that must trigger quality failures or errors |
| `mock_server/` | A drop-in mock of the API that replays `examples/` (no models needed) |

## Run the mock

```
cd mock_server
pip install -r requirements.txt
uvicorn mock_server:app --port 8000
```

- Endpoints: `GET /health` and `POST /predict` (multipart field `image`), as in the real API.
- Add `?scenario=quality_fail_blurry` (or any name from `GET /mock/scenarios`) to force a response.
- Uploading a file from `sample_images/` returns that file's real recorded answer.
- The `X-Mock-Scenario` response header says which example was returned.
- Set `MOCK_DELAY_S=0` to remove the 3 s simulated latency.

## What each sample image should produce

| File | Expected result |
|---|---|
| `img1_e12f9f19d1be.png` | not referable (risk 0.00001) |
| `img2_a505981d1cab.png` | referable (risk 0.935) |
| `img3_7a6e384a0846.png` | referable (risk 0.998) |
| `img4_3ac3fbfca7d4.png` | referable (risk 1.000) |
| `img5_ae8472f8d310.png` | not referable, borderline (risk 0.411; cutoff 0.416) |
| `bad_blurry.jpg` | `image_quality_ok: false` (blurry) |
| `bad_dark.jpg` | `image_quality_ok: false` (too dark) |
| `bad_not_a_retina.jpg` | `image_quality_ok: false` (not a retina) |
| `bad_too_small.jpg` | 400 `image_too_small` |
| `bad_not_an_image.txt` | 415 `unsupported_file_type` |
