"""DR screening API.

Privacy: uploaded images and results are processed in memory only and never
written to disk or logged.
"""
from __future__ import annotations

import base64
import io
import logging
from contextlib import asynccontextmanager
from typing import Optional

import numpy as np
import torch
from fastapi import FastAPI, File, Query, Request, UploadFile
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import BaseModel, Field

from .config import Settings, load_settings
from .models import DRModels
from .preprocessing import preprocess_for_model
from .quality import assess_quality

log = logging.getLogger("dr_api")

DISCLAIMER = "Screening aid only. Not a diagnosis."
ALLOWED_FORMATS = {"JPEG", "PNG"}
GRADE_NAMES = ["No DR", "Mild", "Moderate", "Severe", "Proliferative"]


# ---------------------------------------------------------------- schemas
class HealthResponse(BaseModel):
    status: str = Field(examples=["ok"])
    model_version: str = Field(examples=["ensemble-s42-v1"])


class PredictResponse(BaseModel):
    referable: bool = Field(description="True if risk >= cutoff: refer the patient to an eye doctor.")
    risk: float = Field(ge=0, le=1, description="P(grade 2) + P(grade 3) + P(grade 4).")
    cutoff: float = Field(description="Referral threshold applied to `risk`.")
    grade_probabilities: list[float] = Field(
        min_length=5, max_length=5,
        description="Ensemble probabilities for grades 0-4: " + ", ".join(GRADE_NAMES) + ".",
    )
    predicted_grade: int = Field(ge=0, le=4, description="argmax of grade_probabilities.")
    heatmap_png_base64: Optional[str] = Field(
        description="PNG (512x512), base64: GradCAM of the referral margin from ConvNeXt-Tiny "
                    "(not the ensemble), jet colormap at alpha 0.45 over the cropped photo. "
                    "null when heatmap=false."
    )
    image_quality_ok: bool = Field(
        description="False if the photo failed the quality check. If false, the result is NOT "
                    "reliable and the UI must ask for a retake rather than show it as a finding."
    )
    warnings: list[str] = Field(description="Human-readable warnings to show the health worker.")
    model_version: str
    disclaimer: str = Field(examples=[DISCLAIMER])


class ErrorDetail(BaseModel):
    code: str = Field(examples=["unsupported_file_type"])
    message: str


class ErrorResponse(BaseModel):
    error: ErrorDetail


class APIError(Exception):
    def __init__(self, status: int, code: str, message: str):
        self.status, self.code, self.message = status, code, message


ERROR_RESPONSES = {
    400: {"model": ErrorResponse, "description": "Corrupt image (`corrupt_image`) or image too small (`image_too_small`)."},
    413: {"model": ErrorResponse, "description": "File over size limit (`file_too_large`) or too many pixels (`image_dimensions_too_large`)."},
    415: {"model": ErrorResponse, "description": "Not a JPEG/PNG (`unsupported_file_type`)."},
    422: {"model": ErrorResponse, "description": "Missing `image` field (`invalid_request`)."},
    503: {"model": ErrorResponse, "description": "Models not loaded yet (`not_ready`)."},
}


# ---------------------------------------------------------------- app
def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or load_settings()

    @asynccontextmanager
    async def lifespan(app: FastAPI):
        if settings.torch_threads > 0:
            torch.set_num_threads(settings.torch_threads)
        Image.MAX_IMAGE_PIXELS = settings.max_image_pixels
        app.state.models = DRModels(settings)
        log.info("Models loaded (%s)", settings.model_version)
        yield
        app.state.models = None

    app = FastAPI(
        title="Diabetic Retinopathy Screening API",
        version=settings.model_version,
        description=(
            "Upload one colour fundus photograph; get a referral recommendation, a risk score and "
            "a GradCAM heatmap. **" + DISCLAIMER + "** Images are not stored."
        ),
        lifespan=lifespan,
    )
    app.state.settings = settings
    app.state.models = None

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET", "POST"],
            allow_headers=["*"],
        )

    @app.exception_handler(APIError)
    async def _api_error(_: Request, exc: APIError):
        return JSONResponse(status_code=exc.status,
                            content={"error": {"code": exc.code, "message": exc.message}})

    @app.exception_handler(RequestValidationError)
    async def _validation_error(_: Request, exc: RequestValidationError):
        msg = "; ".join(f"{'.'.join(map(str, e['loc']))}: {e['msg']}" for e in exc.errors())
        return JSONResponse(status_code=422,
                            content={"error": {"code": "invalid_request", "message": msg}})

    @app.get("/health", response_model=HealthResponse, tags=["meta"])
    def health():
        if app.state.models is None:
            raise APIError(503, "not_ready", "Models are still loading.")
        return HealthResponse(status="ok", model_version=settings.model_version)

    @app.post("/predict", response_model=PredictResponse, responses=ERROR_RESPONSES, tags=["screening"])
    def predict(
        image: UploadFile = File(..., description="Colour fundus photo, JPEG or PNG, max 10 MB."),
        heatmap: bool = Query(True, description="Set false to skip GradCAM (faster)."),
    ):
        models: DRModels | None = app.state.models
        if models is None:
            raise APIError(503, "not_ready", "Models are still loading.")

        rgb, was_gray = _read_image(image, settings)
        quality = assess_quality(rgb, settings, was_grayscale=was_gray)
        pre = preprocess_for_model(rgb)

        with models.lock:
            out = models.predict(pre.tensor)
            png = models.heatmap_png(pre.tensor, pre.enhanced_rgb, pre.display_rgb) if heatmap else None

        probs = out.probabilities
        risk = float(sum(probs[g] for g in settings.referable_grades))
        warnings = list(quality.warnings)
        if not quality.ok:
            warnings.append("Image quality check failed: this result is NOT reliable. Retake the photo.")
        if not settings.preprocessing_verified:
            warnings.append("Service configuration not yet validated against the reference model outputs.")

        return PredictResponse(
            referable=risk >= settings.cutoff,
            risk=risk,
            cutoff=settings.cutoff,
            grade_probabilities=[float(p) for p in probs],
            predicted_grade=int(np.argmax(probs)),
            heatmap_png_base64=base64.b64encode(png).decode("ascii") if png else None,
            image_quality_ok=quality.ok,
            warnings=warnings,
            model_version=settings.model_version,
            disclaimer=DISCLAIMER,
        )

    return app


def _read_image(upload: UploadFile, settings: Settings) -> tuple[np.ndarray, bool]:
    data = upload.file.read(settings.max_upload_bytes + 1)
    if len(data) > settings.max_upload_bytes:
        raise APIError(413, "file_too_large",
                       f"File exceeds {settings.max_upload_bytes // (1024 * 1024)} MB limit.")
    if not data:
        raise APIError(400, "corrupt_image", "Uploaded file is empty.")

    try:
        img = Image.open(io.BytesIO(data))
        fmt = img.format
    except UnidentifiedImageError:
        raise APIError(415, "unsupported_file_type", "File is not a recognised image. Upload a JPEG or PNG.")
    except Image.DecompressionBombError:
        raise APIError(413, "image_dimensions_too_large", "Image has too many pixels.")

    if fmt not in ALLOWED_FORMATS:
        raise APIError(415, "unsupported_file_type", f"{fmt} images are not supported. Upload a JPEG or PNG.")
    w, h = img.size
    if w * h > settings.max_image_pixels:
        raise APIError(413, "image_dimensions_too_large",
                       f"Image is {w}x{h}; maximum is {settings.max_image_pixels:,} pixels.")
    if min(w, h) < settings.min_image_side:
        raise APIError(400, "image_too_small",
                       f"Image is {w}x{h}; each side must be at least {settings.min_image_side} px.")

    try:
        img.load()
        img = ImageOps.exif_transpose(img)
    except Image.DecompressionBombError:
        raise APIError(413, "image_dimensions_too_large", "Image has too many pixels.")
    except Exception:
        raise APIError(400, "corrupt_image", "Image file is corrupt or truncated.")

    was_gray = img.mode in {"1", "L", "LA", "I", "I;16", "F"}
    if img.mode in {"RGBA", "LA", "P"}:
        img = img.convert("RGBA")
        bg = Image.new("RGBA", img.size, (0, 0, 0, 255))
        img = Image.alpha_composite(bg, img)
    rgb = np.asarray(img.convert("RGB"), dtype=np.uint8)
    if not was_gray:
        # a colour file whose channels are identical is still grayscale
        sample = rgb[::8, ::8].astype(np.int16)
        was_gray = bool(np.abs(sample[..., 0] - sample[..., 1]).max() <= 2
                        and np.abs(sample[..., 1] - sample[..., 2]).max() <= 2)
    return rgb, was_gray


app = create_app()
