"""
Pydantic schemas for FarmBot FastAPI endpoints.
"""

from __future__ import annotations

from typing import Literal, Optional

from pydantic import BaseModel, Field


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


# ── NPK / Soil Analysis ───────────────────────────────────────────────────────

class NpkInput(BaseModel):
    """Optional soil measurements. All fields are optional."""
    nitrogen: Optional[float] = Field(
        None, ge=0, le=10000,
        description="Nitrogen (N) in ppm (mg/kg). Optional."
    )
    phosphorus: Optional[float] = Field(
        None, ge=0, le=10000,
        description="Phosphorus (P) in ppm (mg/kg). Optional."
    )
    potassium: Optional[float] = Field(
        None, ge=0, le=10000,
        description="Potassium (K) in ppm (mg/kg). Optional."
    )
    electrical_conductivity: Optional[float] = Field(
        None, ge=0, le=100,
        description="Electrical conductivity (EC) in dS/m. Optional."
    )
    moisture: Optional[float] = Field(
        None, ge=0, le=100,
        description="Soil moisture content in %. Optional."
    )
    temperature: Optional[float] = Field(
        None, ge=-50, le=100,
        description="Soil temperature in °C. Optional."
    )
    ph: Optional[float] = Field(
        None, ge=0, le=14,
        description="Soil pH (0–14). Optional."
    )


NutrientLevel = Literal["Low", "Normal", "High", "Not provided"]


class NutrientStatus(BaseModel):
    value: Optional[float] = None
    level: NutrientLevel
    note: str


class NpkSummary(BaseModel):
    nitrogen: NutrientStatus
    phosphorus: NutrientStatus
    potassium: NutrientStatus
    electrical_conductivity: NutrientStatus
    moisture: NutrientStatus
    temperature: NutrientStatus
    ph: NutrientStatus
    overall_note: str


class DetectionSummary(BaseModel):
    """Simplified detection info sent to the Gemini endpoint."""
    plant: str
    condition: str
    confidence: float


class AnalysisRequest(BaseModel):
    """
    Combined payload for the /api/analyze endpoint.
    All fields are optional – send what you have.
    """
    npk: Optional[NpkInput] = None
    detections: Optional[list[DetectionSummary]] = None


class AnalysisResponse(BaseModel):
    soil_health: str
    plant_health: str
    recommendations: str
    npk_summary: Optional[NpkSummary] = None
    sources_used: list[str]       # e.g. ["npk", "image"]
    is_fallback: bool = False     # True when Gemini was unavailable
