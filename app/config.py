"""Runtime configuration.

Values come from environment variables; anything not set falls back to
``<MODEL_DIR>/config.json`` (shipped with the weights) and then to the
defaults below. The referral cutoff defaults to 0.416 and must not be tuned.
"""
from __future__ import annotations

import json
import os
from dataclasses import dataclass, field
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def _env(name: str, default):
    raw = os.getenv(name)
    if raw is None or raw == "":
        return default
    if isinstance(default, bool):
        return raw.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(default, int):
        return int(raw)
    if isinstance(default, float):
        return float(raw)
    return raw


@dataclass(frozen=True)
class Settings:
    model_dir: Path
    convnext_weights: str
    resnet_weights: str
    vit_weights: str
    model_version: str
    cutoff: float
    referable_grades: tuple[int, ...]
    cors_origins: list[str] = field(default_factory=list)
    max_upload_bytes: int = 10 * 1024 * 1024
    min_image_side: int = 256
    max_image_pixels: int = 50_000_000
    torch_threads: int = 0  # 0 = let torch decide
    # Verified 2026-12-03: tests/test_parity.py matches the notebook to <=1.5e-6.
    # Set false to make every response carry an "unvalidated" warning.
    preprocessing_verified: bool = True
    # Image-quality heuristics (uncalibrated defaults, see README).
    q_min_retina_fraction: float = 0.20
    q_min_brightness: float = 30.0
    q_min_sharpness: float = 6.0
    q_min_red_blue_ratio: float = 1.15
    q_min_saturation: float = 0.08
    access_log: bool = False


def load_settings() -> Settings:
    model_dir = Path(_env("DR_MODEL_DIR", str(ROOT / "dr_models")))
    file_cfg: dict = {}
    cfg_path = model_dir / "config.json"
    if cfg_path.exists():
        file_cfg = json.loads(cfg_path.read_text())

    origins = _env("DR_CORS_ORIGINS", "")
    return Settings(
        model_dir=model_dir,
        convnext_weights=_env("DR_CONVNEXT_WEIGHTS", "DEP_convnext_t_s42.pt"),
        resnet_weights=_env("DR_RESNET_WEIGHTS", "DEP_resnet50_s42.pt"),
        vit_weights=_env("DR_VIT_WEIGHTS", "DEP_vit_b_s42.pt"),
        model_version=_env("DR_MODEL_VERSION", file_cfg.get("model_version", "ensemble-s42-v1")),
        cutoff=_env("DR_CUTOFF", float(file_cfg.get("cutoff", 0.416))),
        referable_grades=tuple(file_cfg.get("referable_grades", [2, 3, 4])),
        cors_origins=[o.strip() for o in origins.split(",") if o.strip()],
        max_upload_bytes=_env("DR_MAX_UPLOAD_BYTES", 10 * 1024 * 1024),
        min_image_side=_env("DR_MIN_IMAGE_SIDE", 256),
        max_image_pixels=_env("DR_MAX_IMAGE_PIXELS", 50_000_000),
        torch_threads=_env("DR_TORCH_THREADS", 0),
        preprocessing_verified=_env("DR_PREPROCESSING_VERIFIED", True),
        q_min_retina_fraction=_env("DR_Q_MIN_RETINA_FRACTION", 0.20),
        q_min_brightness=_env("DR_Q_MIN_BRIGHTNESS", 30.0),
        q_min_sharpness=_env("DR_Q_MIN_SHARPNESS", 6.0),
        q_min_red_blue_ratio=_env("DR_Q_MIN_RED_BLUE_RATIO", 1.15),
        q_min_saturation=_env("DR_Q_MIN_SATURATION", 0.08),
        access_log=_env("DR_ACCESS_LOG", False),
    )
