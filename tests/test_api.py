import base64
import io

import numpy as np
from PIL import Image

from app.main import DISCLAIMER
from tests.conftest import post

KEYS = {"referable", "risk", "cutoff", "grade_probabilities", "predicted_grade", "heatmap_png_base64",
        "image_quality_ok", "warnings", "model_version", "disclaimer"}


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok", "model_version": "ensemble-s42-v1"}


def test_predict_contract(client, fundus_jpg):
    r = post(client, fundus_jpg)
    assert r.status_code == 200, r.text
    j = r.json()
    assert set(j) == KEYS
    p = np.array(j["grade_probabilities"])
    assert p.shape == (5,) and np.all(p >= 0) and abs(p.sum() - 1) < 1e-6
    assert abs(j["risk"] - p[2:].sum()) < 1e-9
    assert j["cutoff"] == 0.416
    assert j["referable"] == (j["risk"] >= 0.416)
    assert j["predicted_grade"] == int(p.argmax())
    assert j["disclaimer"] == DISCLAIMER
    assert j["image_quality_ok"] is True
    hm = Image.open(io.BytesIO(base64.b64decode(j["heatmap_png_base64"])))
    assert hm.format == "PNG" and hm.size == (512, 512)


def test_heatmap_optional_and_does_not_change_scores(client, fundus_jpg):
    a = post(client, fundus_jpg).json()
    b = post(client, fundus_jpg, heatmap="false").json()
    c = post(client, fundus_jpg).json()
    assert b["heatmap_png_base64"] is None
    assert a["grade_probabilities"] == b["grade_probabilities"] == c["grade_probabilities"]


def test_png_and_rgba_accepted(client):
    from tests.conftest import encode, synthetic_fundus

    rgba = Image.fromarray(synthetic_fundus()).convert("RGBA")
    r = post(client, encode(rgba, "PNG"), name="eye.png", ctype="image/png", heatmap="false")
    assert r.status_code == 200


def test_good_image_has_no_warnings(client, fundus_jpg):
    j = post(client, fundus_jpg, heatmap="false").json()
    assert j["warnings"] == []


def test_cors_preflight(monkeypatch):
    from fastapi.testclient import TestClient

    monkeypatch.setenv("DR_CORS_ORIGINS", "http://localhost:5173")
    from app.config import load_settings
    from app.main import create_app

    app = create_app(load_settings())
    c = TestClient(app)  # no lifespan -> models not loaded, fine for preflight
    r = c.options("/predict", headers={"Origin": "http://localhost:5173",
                                      "Access-Control-Request-Method": "POST"})
    assert r.headers.get("access-control-allow-origin") == "http://localhost:5173"
    r = c.options("/predict", headers={"Origin": "http://evil.example",
                                      "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in r.headers


def test_openapi_documents_predict(client):
    spec = client.get("/openapi.json").json()
    op = spec["paths"]["/predict"]["post"]
    assert {"200", "400", "413", "415", "422"} <= set(op["responses"])


def test_default_cutoff_is_0416(monkeypatch):
    # Decision 2026-12-03: keep the specified 0.416, not the unrounded 0.41564 from expected.json.
    monkeypatch.delenv("DR_CUTOFF", raising=False)
    from app.config import load_settings

    assert load_settings().cutoff == 0.416
