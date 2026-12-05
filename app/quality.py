"""Cheap image-quality gate: not a retina / too dark / too blurry.

These are heuristics with uncalibrated thresholds (configurable via env).
They should be tuned on a sample of real field photos before deployment.
"""
from __future__ import annotations

from dataclasses import dataclass, field

import cv2
import numpy as np

from .config import Settings

ANALYSIS_SIZE = 512


@dataclass
class QualityReport:
    ok: bool
    warnings: list[str] = field(default_factory=list)
    metrics: dict[str, float] = field(default_factory=dict)


def assess_quality(rgb: np.ndarray, settings: Settings, was_grayscale: bool = False) -> QualityReport:
    img = cv2.resize(rgb, (ANALYSIS_SIZE, ANALYSIS_SIZE), interpolation=cv2.INTER_AREA)
    gray = cv2.cvtColor(img, cv2.COLOR_RGB2GRAY)
    mask = gray > 10  # retina field = everything brighter than the black surround

    retina_fraction = float(mask.mean())
    warnings: list[str] = []
    metrics = {"retina_fraction": retina_fraction}

    if was_grayscale:
        warnings.append(
            "Image is grayscale. The model was trained on colour fundus photographs; "
            "please retake the photo in colour."
        )

    if retina_fraction < settings.q_min_retina_fraction:
        warnings.append("Image is too dark or does not show a retina. Please retake the photo.")
        return QualityReport(ok=False, warnings=warnings, metrics=metrics)

    px = img[mask].astype(np.float32)
    brightness = float(gray[mask].mean())
    r, b = px[:, 0].mean(), px[:, 2].mean()
    red_blue = float(r / max(b, 1.0))
    hsv = cv2.cvtColor(img, cv2.COLOR_RGB2HSV)
    saturation = float(hsv[..., 1][mask].mean() / 255.0)

    # Sharpness: Laplacian variance of the green channel inside the retina,
    # eroded so the bright field edge does not count as detail.
    inner = cv2.erode(mask.astype(np.uint8), np.ones((15, 15), np.uint8)).astype(bool)
    lap = cv2.Laplacian(img[..., 1], cv2.CV_64F)
    sharpness = float(lap[inner].var()) if inner.any() else 0.0

    metrics.update(brightness=brightness, red_blue_ratio=red_blue,
                   saturation=saturation, sharpness=sharpness)

    if brightness < settings.q_min_brightness:
        warnings.append("Image is too dark. Please retake with better illumination.")
    if not was_grayscale and (red_blue < settings.q_min_red_blue_ratio
                              or saturation < settings.q_min_saturation):
        warnings.append("Image does not look like a colour retina (fundus) photograph.")
    if sharpness < settings.q_min_sharpness:
        warnings.append("Image appears blurry or out of focus. Please retake the photo.")

    return QualityReport(ok=not warnings, warnings=warnings, metrics=metrics)
