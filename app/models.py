"""Model construction, ensemble inference and GradCAM.

Construction exactly as in training:
  * ConvNeXt: timm "convnext_tiny", num_classes=5
  * ResNet50: torchvision resnet50(weights=None) with fc = Linear(2048, 5)
  * ViT:      timm "vit_base_patch16_224.augreg_in21k_ft_in1k", num_classes=5, img_size=512
Weights are state_dicts (best epoch by validation QWK), loaded strictly.
"""
from __future__ import annotations

import threading
from dataclasses import dataclass

import cv2
import numpy as np
import timm
import torch
import torchvision
from pytorch_grad_cam import GradCAM
from torch import nn

from .config import Settings


class ReferralMarginTarget:
    """GradCAM target: logsumexp(logits[2:]) - logsumexp(logits[:2])."""

    def __call__(self, out: torch.Tensor) -> torch.Tensor:
        return torch.logsumexp(out[..., 2:], -1) - torch.logsumexp(out[..., :2], -1)


HEATMAP_ALPHA = 0.45      # weight of the jet colormap in the overlay
MASK_CHANNEL_SUM = 60     # retina mask on the enhanced image: R+G+B > 60


def _load(model: nn.Module, weights_path) -> nn.Module:
    state = torch.load(weights_path, map_location="cpu", weights_only=True)
    model.load_state_dict(state, strict=True)
    return model.eval()


def build_convnext(path) -> nn.Module:
    return _load(timm.create_model("convnext_tiny", pretrained=False, num_classes=5), path)


def build_resnet50(path) -> nn.Module:
    m = torchvision.models.resnet50(weights=None)
    m.fc = nn.Linear(2048, 5)
    return _load(m, path)


def build_vit(path) -> nn.Module:
    m = timm.create_model("vit_base_patch16_224.augreg_in21k_ft_in1k", pretrained=False,
                          num_classes=5, img_size=512)
    return _load(m, path)


def postprocess_cam(cam: np.ndarray, enhanced_rgb: np.ndarray) -> np.ndarray:
    """Mask to the retina (enhanced image channel-sum > 60), then min-max normalise to 0-1."""
    if cam.shape != enhanced_rgb.shape[:2]:
        cam = cv2.resize(cam, (enhanced_rgb.shape[1], enhanced_rgb.shape[0]))
    mask = (enhanced_rgb.astype(np.int32).sum(axis=2) > MASK_CHANNEL_SUM).astype(np.float32)
    cam = cam.astype(np.float32) * mask
    lo, hi = float(cam.min()), float(cam.max())
    return (cam - lo) / (hi - lo) if hi > lo else np.zeros_like(cam)


def overlay(cam01: np.ndarray, background_rgb: np.ndarray, alpha: float = HEATMAP_ALPHA) -> np.ndarray:
    heat = cv2.applyColorMap(np.uint8(np.round(255 * cam01)), cv2.COLORMAP_JET)
    heat = cv2.cvtColor(heat, cv2.COLOR_BGR2RGB).astype(np.float32)
    out = alpha * heat + (1 - alpha) * background_rgb.astype(np.float32)
    return np.clip(np.round(out), 0, 255).astype(np.uint8)


@dataclass
class EnsembleOutput:
    probabilities: np.ndarray  # (5,) mean of the three softmax vectors
    per_model: dict[str, np.ndarray]


class DRModels:
    def __init__(self, settings: Settings):
        d = settings.model_dir
        self.convnext = build_convnext(d / settings.convnext_weights)
        self.resnet = build_resnet50(d / settings.resnet_weights)
        self.vit = build_vit(d / settings.vit_weights)
        self._members = {"convnext_tiny": self.convnext, "resnet50": self.resnet, "vit_base": self.vit}
        self._cam = GradCAM(model=self.convnext, target_layers=[self.convnext.stages[3]])
        # GradCAM registers hooks on a shared model; serialise requests.
        self.lock = threading.Lock()

    @torch.inference_mode()
    def predict(self, x: torch.Tensor) -> EnsembleOutput:
        per_model = {
            name: torch.softmax(m(x).float(), dim=1)[0].numpy().astype(np.float64)
            for name, m in self._members.items()
        }
        probs = np.mean(np.stack(list(per_model.values())), axis=0)
        return EnsembleOutput(probabilities=probs, per_model=per_model)

    def gradcam(self, x: torch.Tensor, enhanced_rgb: np.ndarray) -> np.ndarray:
        """Masked, min-max normalised GradCAM (512x512, 0-1) of the referral margin."""
        cam = self._cam(input_tensor=x.clone().float(), targets=[ReferralMarginTarget()])[0]
        return postprocess_cam(cam, enhanced_rgb)

    def heatmap_png(self, x: torch.Tensor, enhanced_rgb: np.ndarray, display_rgb: np.ndarray) -> bytes:
        img = overlay(self.gradcam(x, enhanced_rgb), display_rgb)
        ok, buf = cv2.imencode(".png", cv2.cvtColor(img, cv2.COLOR_RGB2BGR))
        if not ok:
            raise RuntimeError("PNG encoding failed")
        return buf.tobytes()
