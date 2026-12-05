import io

import cv2
import numpy as np
import pytest
from fastapi.testclient import TestClient
from PIL import Image


def synthetic_fundus(size: int = 1024, seed: int = 0) -> np.ndarray:
    """RGB uint8 image that looks roughly like a fundus photo (orange disc, vessels, black surround)."""
    rng = np.random.default_rng(seed)
    img = np.zeros((size, size, 3), np.uint8)
    c = size // 2
    cv2.circle(img, (c, c), int(size * 0.44), (180, 70, 40), -1)
    cv2.circle(img, (int(c * 1.27), c), size // 17, (240, 200, 150), -1)
    for a in rng.uniform(0, 2 * np.pi, 40):
        end = (int(c + size * 0.4 * np.cos(a)), int(c + size * 0.4 * np.sin(a)))
        cv2.line(img, (c, c), end, (120, 30, 20), max(2, size // 340))
    noise = rng.normal(0, 4, img.shape)
    inside = img.sum(axis=2, keepdims=True) > 0
    return np.where(inside, np.clip(img + noise, 0, 255), 0).astype(np.uint8)


def encode(rgb_or_pil, fmt: str = "JPEG", **kw) -> bytes:
    im = rgb_or_pil if isinstance(rgb_or_pil, Image.Image) else Image.fromarray(rgb_or_pil)
    buf = io.BytesIO()
    im.save(buf, format=fmt, **kw)
    return buf.getvalue()


@pytest.fixture(scope="session")
def client():
    from app.main import app

    with TestClient(app) as c:
        yield c


@pytest.fixture(scope="session")
def fundus_jpg() -> bytes:
    return encode(synthetic_fundus(), quality=95)


def post(client, data: bytes, name="eye.jpg", ctype="image/jpeg", **params):
    return client.post("/predict", files={"image": (name, data, ctype)}, params=params)
