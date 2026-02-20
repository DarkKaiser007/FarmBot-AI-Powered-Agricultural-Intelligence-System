"""
YOLO model singleton + inference helpers.
Loaded once at startup; reused across all requests.
"""

from __future__ import annotations

import pathlib

import numpy as np
import torch
from PIL import Image
from ultralytics import YOLO

# ── Paths ─────────────────────────────────────────────────────────────────────
# fastapi/ is one level below the repo root
BASE_DIR   = pathlib.Path(__file__).parent.parent
MODEL_PATH = BASE_DIR / "best.pt"

# ── Device ────────────────────────────────────────────────────────────────────
def _select_device() -> str:
    if torch.backends.mps.is_available() and torch.backends.mps.is_built():
        return "mps"
    return "cpu"

DEVICE: str = _select_device()

# ── Singleton ─────────────────────────────────────────────────────────────────
_model: YOLO | None = None


def get_model() -> YOLO:
    """Return the cached YOLO model, loading it on first call."""
    global _model
    if _model is None:
        _model = YOLO(str(MODEL_PATH))
        # Warm-up pass
        dummy = np.zeros((640, 640, 3), dtype=np.uint8)
        _model(dummy, device=DEVICE, imgsz=640, verbose=False)
    return _model


def is_model_loaded() -> bool:
    return _model is not None


# ── Label parser ──────────────────────────────────────────────────────────────
def parse_label(label: str) -> tuple[str, str]:
    """
    Split a compound label like 'Tomato___Early_blight_leaf'
    into (plant, condition).
    """
    clean = label.replace("___", " – ").replace("_", " ")
    if " – " in clean:
        parts = clean.split(" – ", 1)
        return parts[0].strip(), parts[1].strip()
    for keyword in (" leaf", " fruit", " mold", " rust", " spot", " blight",
                    " mites", " rot", " scab", " mildew", " smut", " streak"):
        idx = clean.lower().find(keyword)
        if idx != -1:
            return clean[:idx].strip(), clean[idx:].strip()
    return clean, "N/A"


# ── Inference ─────────────────────────────────────────────────────────────────
def run_inference(pil_image: Image.Image) -> tuple[np.ndarray, list[dict]]:
    """
    Run YOLOv8-OBB inference.

    Parameters
    ----------
    pil_image : PIL.Image (RGB)

    Returns
    -------
    annotated_bgr : np.ndarray  – BGR image with boxes drawn
    detections    : list[dict]  – each dict has:
        label, plant, condition, confidence, cx, cy, w, h, angle
    """
    model = get_model()

    # Resize to 640 while preserving aspect ratio
    pil_image.thumbnail((640, 640), Image.LANCZOS)
    img_np = np.array(pil_image)  # RGB

    results = model(img_np, device=DEVICE, imgsz=640, verbose=False)
    result  = results[0]

    annotated_bgr: np.ndarray = result.plot()

    ih, iw = img_np.shape[:2]
    detections: list[dict] = []

    obb = result.obb
    if obb is not None and len(obb) > 0:
        cls_ids = obb.cls.cpu().numpy().astype(int)
        confs   = obb.conf.cpu().numpy()
        names   = model.names

        # xywhr: [cx, cy, w, h, angle_radians] in pixel coords
        xywhr = obb.xywhr.cpu().numpy() if obb.xywhr is not None else [None] * len(cls_ids)

        for cls_id, conf, box in zip(cls_ids, confs, xywhr):
            label = names.get(cls_id, f"Class {cls_id}")
            plant, condition = parse_label(label)
            det: dict = {
                "label":      label,
                "plant":      plant,
                "condition":  condition,
                "confidence": float(conf),
                "cx": None, "cy": None, "w": None, "h": None, "angle": None,
            }
            if box is not None:
                cx, cy, w, h, angle_rad = box.tolist()
                det.update({
                    "cx":    cx / iw,
                    "cy":    cy / ih,
                    "w":     w  / iw,
                    "h":     h  / ih,
                    "angle": float(np.degrees(angle_rad)),
                })
            detections.append(det)

        detections.sort(key=lambda d: d["confidence"], reverse=True)

    return annotated_bgr, detections
