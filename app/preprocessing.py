"""Fundus image preprocessing - identical to the training notebook.

Order: RGB uint8 -> crop_retina -> resize 512x512 (INTER_AREA squash) ->
CLAHE on the LAB L channel -> ImageNet normalisation on 0-255 values -> CHW float32.

Do not change anything here without re-running tests/test_parity.py.
"""
from __future__ import annotations

from dataclasses import dataclass

import cv2
import numpy as np
import torch

IMG_SIZE = 512
MEAN = np.array([123.675, 116.28, 103.53], dtype=np.float32)
STD = np.array([58.395, 57.12, 57.375], dtype=np.float32)

_clahe_op = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))


@dataclass
class PreprocessResult:
    tensor: torch.Tensor      # 1x3x512x512 float32, model input
    enhanced_rgb: np.ndarray  # 512x512x3 uint8 after CLAHE (what the model sees)
    display_rgb: np.ndarray   # 512x512x3 uint8 cropped+resized photo, no CLAHE (heatmap background)


def crop_retina(img: np.ndarray) -> np.ndarray:
    ys, xs = np.where(img.mean(2) > 10)  # "retina" = pixels with channel-mean > 10
    if len(ys) > 500:                    # only crop if more than 500 such pixels
        img = img[ys.min() : ys.max() + 1, xs.min() : xs.max() + 1]
    return img                           # bounding box, not forced square


def _resize(img: np.ndarray, size: int = IMG_SIZE) -> np.ndarray:
    return cv2.resize(img, (size, size), interpolation=cv2.INTER_AREA)


def _clahe(img: np.ndarray) -> np.ndarray:
    l, a, b = cv2.split(cv2.cvtColor(img, cv2.COLOR_RGB2LAB))
    return cv2.cvtColor(cv2.merge((_clahe_op.apply(l), a, b)), cv2.COLOR_LAB2RGB)


def stretch_clahe(img: np.ndarray, size: int = IMG_SIZE) -> np.ndarray:
    return _clahe(_resize(img, size))


def normalise(img: np.ndarray) -> torch.Tensor:
    x = (img.astype(np.float32) - MEAN) / STD
    return torch.from_numpy(np.ascontiguousarray(x.transpose(2, 0, 1))).unsqueeze(0)


def preprocess_for_model(rgb: np.ndarray) -> PreprocessResult:
    resized = _resize(crop_retina(np.ascontiguousarray(rgb, dtype=np.uint8)))
    enhanced = _clahe(resized)
    return PreprocessResult(tensor=normalise(enhanced), enhanced_rgb=enhanced, display_rgb=resized)
