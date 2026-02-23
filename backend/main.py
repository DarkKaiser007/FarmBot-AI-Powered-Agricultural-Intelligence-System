"""
FarmBot – FastAPI Backend
=========================
Serves the YOLOv8-OBB plant/disease detection model over HTTP.

Run (from the fastapi/ directory):
    uvicorn main:app --reload --host 0.0.0.0 --port 8000

Or from the project root:
    uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
    (requires PYTHONPATH to include the project root)

API endpoints:
    GET  /healthz          – liveness / readiness probe
    POST /api/detect       – run inference on an uploaded image
    GET  /api/classes      – list all model class names
    POST /api/analyze      – Gemini AI analysis (NPK + image detections)
    GET  /docs             – Swagger UI (auto-generated)
    GET  /redoc            – ReDoc UI (auto-generated)
"""

from __future__ import annotations

import sys
import pathlib

from dotenv import load_dotenv
load_dotenv()  # load .env from the project root before anything else

# ── Import path fix ──────────────────────────────────────────────────────────
# Ensure the fastapi/ directory is on sys.path so that sibling modules
# (model, schemas, routers.*) can be imported directly.
_HERE = pathlib.Path(__file__).parent.resolve()
if str(_HERE) not in sys.path:
    sys.path.insert(0, str(_HERE))

# ── FastAPI ──────────────────────────────────────────────────────────────────
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from model import DEVICE, get_model, is_model_loaded
from routers.detection import router as detection_router
from routers.rpi_stream import router as rpi_stream_router, get_reader
from routers.analysis import router as analysis_router
from schemas import HealthResponse

# ── App ───────────────────────────────────────────────────────────────────────
app = FastAPI(
    title="FarmBot API",
    description=(
        "REST API for AI-powered plant and disease detection "
        "using YOLOv8n-OBB (best.pt)."
    ),
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# ── CORS ──────────────────────────────────────────────────────────────────────
# Allow all origins during development; tighten before production.
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ── Startup – pre-load model ──────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event() -> None:
    """Load YOLO model at startup so the first request isn't slow."""
    get_model()
    # Start the RPi RTSP → MJPEG reader thread
    get_reader().start()


@app.on_event("shutdown")
async def shutdown_event() -> None:
    """Clean up resources on server shutdown."""
    get_reader().stop()


# ── Health check ──────────────────────────────────────────────────────────────
@app.get("/healthz", response_model=HealthResponse, tags=["meta"])
async def health() -> HealthResponse:
    """Liveness / readiness probe. Returns 200 when the model is loaded."""
    return HealthResponse(
        status="ok",
        model_loaded=is_model_loaded(),
        device=DEVICE,
    )


# ── Routers ───────────────────────────────────────────────────────────────────
app.include_router(detection_router)
app.include_router(rpi_stream_router)
app.include_router(analysis_router)
