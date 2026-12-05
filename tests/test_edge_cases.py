import cv2
import numpy as np
from PIL import Image

from tests.conftest import encode, post, synthetic_fundus


def err(r):
    return r.json()["error"]["code"]


def test_missing_field(client):
    r = client.post("/predict", files={"file": ("x.jpg", b"123", "image/jpeg")})
    assert r.status_code == 422 and err(r) == "invalid_request"


def test_empty_file(client):
    r = post(client, b"")
    assert r.status_code == 400 and err(r) == "corrupt_image"


def test_corrupt_jpeg(client, fundus_jpg):
    r = post(client, fundus_jpg[: len(fundus_jpg) // 3])
    assert r.status_code == 400 and err(r) == "corrupt_image"


def test_random_bytes_named_jpg(client):
    r = post(client, np.random.default_rng(0).bytes(5000))
    assert r.status_code == 415 and err(r) == "unsupported_file_type"


def test_text_file(client):
    r = post(client, b"patient name: test\n" * 50, name="notes.txt", ctype="text/plain")
    assert r.status_code == 415 and err(r) == "unsupported_file_type"


def test_wrong_image_type_gif(client):
    r = post(client, encode(synthetic_fundus(), "GIF"), name="eye.gif", ctype="image/gif")
    assert r.status_code == 415 and err(r) == "unsupported_file_type"


def test_file_over_10mb(client):
    noise = np.random.default_rng(1).integers(0, 256, (2200, 2200, 3), dtype=np.uint8)
    data = encode(noise, "PNG", compress_level=0)
    assert len(data) > 10 * 1024 * 1024
    r = post(client, data, name="big.png", ctype="image/png")
    assert r.status_code == 413 and err(r) == "file_too_large"


def test_too_many_pixels(client):
    data = encode(Image.new("L", (9000, 9000)), "PNG")  # tiny file, 81 MP
    assert len(data) < 10 * 1024 * 1024
    r = post(client, data, name="bomb.png", ctype="image/png")
    assert r.status_code == 413 and err(r) == "image_dimensions_too_large"


def test_too_small(client):
    r = post(client, encode(synthetic_fundus(size=128)))
    assert r.status_code == 400 and err(r) == "image_too_small"


def test_grayscale_is_processed_but_flagged(client):
    gray = cv2.cvtColor(synthetic_fundus(), cv2.COLOR_RGB2GRAY)
    for data in (encode(gray, "PNG"), encode(np.stack([gray] * 3, -1), "JPEG")):
        r = post(client, data, heatmap="false")
        assert r.status_code == 200
        j = r.json()
        assert j["image_quality_ok"] is False
        assert any("grayscale" in w for w in j["warnings"])
        assert any("NOT reliable" in w for w in j["warnings"])


def test_black_image(client):
    j = post(client, encode(np.zeros((800, 800, 3), np.uint8)), heatmap="false").json()
    assert j["image_quality_ok"] is False


def test_dark_image(client):
    dark = (synthetic_fundus().astype(np.float32) * 0.12).astype(np.uint8)
    j = post(client, encode(dark), heatmap="false").json()
    assert j["image_quality_ok"] is False
    assert any("dark" in w for w in j["warnings"])


def test_blurry_image(client):
    blurry = cv2.GaussianBlur(synthetic_fundus(), (0, 0), 12)
    j = post(client, encode(blurry), heatmap="false").json()
    assert j["image_quality_ok"] is False
    assert any("blurry" in w for w in j["warnings"])


def test_not_a_retina(client):
    # bright blue-sky / grey-document style pictures
    rng = np.random.default_rng(3)
    sky = np.zeros((800, 800, 3), np.uint8); sky[:] = (110, 160, 230)
    sky = np.clip(sky + rng.normal(0, 20, sky.shape), 0, 255).astype(np.uint8)
    doc = np.zeros((800, 800, 3), np.uint8); doc[:] = (238, 232, 215)  # cream paper
    for y in range(40, 760, 30):
        doc[y:y + 4, 60:740] = 20
    for img in (sky, doc):
        j = post(client, encode(img), heatmap="false").json()
        assert j["image_quality_ok"] is False
        assert any("retina" in w for w in j["warnings"])


def test_exif_rotation_does_not_crash(client):
    im = Image.fromarray(synthetic_fundus())
    exif = im.getexif(); exif[0x0112] = 6
    r = post(client, encode(im, "JPEG", exif=exif), heatmap="false")
    assert r.status_code == 200
