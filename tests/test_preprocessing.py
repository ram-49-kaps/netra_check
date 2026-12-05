"""Checks app.preprocessing against the notebook code, copied verbatim below."""
import cv2
import numpy as np
import torch
from PIL import Image

from app.models import MASK_CHANNEL_SUM, ReferralMarginTarget, postprocess_cam
from app.preprocessing import crop_retina, preprocess_for_model
from tests.conftest import encode, synthetic_fundus

# ---- notebook reference (verbatim) -------------------------------------------
clahe_op = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))


def nb_crop_retina(img):
    ys, xs = np.where(img.mean(2) > 10)
    if len(ys) > 500:
        img = img[ys.min():ys.max() + 1, xs.min():xs.max() + 1]
    return img


def nb_stretch_clahe(img, S=512):
    img = cv2.resize(img, (S, S), interpolation=cv2.INTER_AREA)
    l, a, b = cv2.split(cv2.cvtColor(img, cv2.COLOR_RGB2LAB))
    return cv2.cvtColor(cv2.merge((clahe_op.apply(l), a, b)), cv2.COLOR_LAB2RGB)


def nb_tensor(rgb):
    x = nb_stretch_clahe(nb_crop_retina(rgb)).astype(np.float32)
    x = (x - np.array([123.675, 116.28, 103.53], np.float32)) / np.array([58.395, 57.12, 57.375], np.float32)
    return torch.from_numpy(x.transpose(2, 0, 1).copy()).unsqueeze(0)
# ------------------------------------------------------------------------------


def test_tensor_identical_to_notebook():
    for seed, size in [(0, 1024), (1, 777)]:
        rgb = synthetic_fundus(size=size, seed=seed)
        rgb = rgb[:, 40:]  # non-square input
        got = preprocess_for_model(rgb)
        assert got.tensor.dtype == torch.float32 and got.tensor.shape == (1, 3, 512, 512)
        assert torch.equal(got.tensor, nb_tensor(rgb))


def test_crop_is_bounding_box_not_square():
    img = np.zeros((600, 900, 3), np.uint8)
    img[100:300, 200:700] = 200
    assert crop_retina(img).shape == (200, 500, 3)


def test_no_crop_with_500_or_fewer_bright_pixels():
    img = np.zeros((400, 400, 3), np.uint8)
    img[10:30, 10:35] = 200  # exactly 500 pixels
    assert crop_retina(img).shape == img.shape
    img[10:31, 10:35] = 200  # 525 pixels
    assert crop_retina(img).shape == (21, 25, 3)


def test_crop_threshold_is_channel_mean_gt_10():
    img = np.zeros((300, 300, 3), np.uint8)
    img[50:100, 50:100] = (30, 0, 0)  # mean 10 -> not retina
    img[150:200, 150:200] = (31, 0, 2)  # mean 11 -> retina
    assert crop_retina(img).shape == (50, 50, 3)


def test_pil_png_decode_matches_cv2_imread(tmp_path):
    rgb = synthetic_fundus(seed=4)
    path = tmp_path / "x.png"
    path.write_bytes(encode(rgb, "PNG"))
    via_cv2 = cv2.cvtColor(cv2.imread(str(path)), cv2.COLOR_BGR2RGB)
    via_pil = np.asarray(Image.open(path).convert("RGB"))
    assert np.array_equal(via_cv2, via_pil)


def test_referral_margin_target():
    z = torch.tensor([1.0, 2.0, 0.5, -1.0, 3.0])
    want = torch.logsumexp(z[2:], 0) - torch.logsumexp(z[:2], 0)
    assert torch.allclose(ReferralMarginTarget()(z), want)
    assert torch.allclose(ReferralMarginTarget()(z[None]), want[None])


def test_cam_masked_and_minmax():
    enhanced = np.zeros((512, 512, 3), np.uint8)
    enhanced[100:400, 100:400] = 30  # sum 90 > 60 -> retina
    enhanced[0:50, 0:50] = 20        # sum 60 -> not retina
    cam = np.random.default_rng(0).uniform(0.2, 1.0, (512, 512)).astype(np.float32)
    out = postprocess_cam(cam, enhanced)
    assert out.min() == 0 and abs(out.max() - 1) < 1e-6
    assert np.all(out[0:50, 0:50] == 0) and np.all(out[enhanced.sum(2) <= MASK_CHANNEL_SUM] == 0)
