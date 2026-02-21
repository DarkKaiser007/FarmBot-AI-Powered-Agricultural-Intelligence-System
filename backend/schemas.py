"""
Pydantic schemas for FarmBot FastAPI endpoints.
"""

from __future__ import annotations

from pydantic import BaseModel


# ── Detection output ──────────────────────────────────────────────────────────

class Detection(BaseModel):
    label: str
    plant: str
    condition: str
    confidence: float          # 0.0 – 1.0
    # Oriented bounding box (centre-x, centre-y, w, h, angle in degrees)
    # All coordinates are normalised to [0, 1] relative to the image dims.
    cx: float | None = None
    cy: float | None = None
    w: float | None = None
    h: float | None = None
    angle: float | None = None


class DetectionResponse(BaseModel):
    detections: list[Detection]
    count: int
    image_width: int
    image_height: int
    device: str


# ── Health check ──────────────────────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str        # "ok"
    model_loaded: bool
    device: str


# ── Classes list ──────────────────────────────────────────────────────────────

class ClassesResponse(BaseModel):
    classes: dict[int, str]   # {class_id: class_name}
    count: int
