"""
Detection router – /api/detect
"""

from __future__ import annotations

import base64
from io import BytesIO

import numpy as np
from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import JSONResponse
from PIL import Image

from model import DEVICE, get_model, run_inference
from schemas import ClassesResponse, DetectionResponse

router = APIRouter(prefix="/api", tags=["detection"])


# ── POST /api/detect ──────────────────────────────────────────────────────────
@router.post("/detect", response_model=DetectionResponse)
async def detect(
    file: UploadFile = File(..., description="Plant image (JPEG / PNG / WEBP)"),
    return_annotated: bool = False,
):
    """
    Run YOLOv8-OBB inference on the uploaded image.

    - **file**: plant image
    - **return_annotated**: if *true*, the response includes a base-64-encoded
      annotated JPEG under the key `annotated_image`.
    """
    # Validate MIME type
    if file.content_type not in {"image/jpeg", "image/png", "image/webp"}:
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported media type: {file.content_type}. "
                   "Use JPEG, PNG, or WEBP.",
        )

    # Read & decode
    try:
        raw = await file.read()
        pil_image = Image.open(BytesIO(raw)).convert("RGB")
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not decode image: {exc}") from exc

    img_w, img_h = pil_image.size

    # Run inference
    try:
        annotated_bgr, detections = run_inference(pil_image)
    except Exception as exc:
        raise HTTPException(status_code=500, detail=f"Inference error: {exc}") from exc

    # Build response payload
    payload: dict = {
        "detections":   detections,
        "count":        len(detections),
        "image_width":  img_w,
        "image_height": img_h,
        "device":       DEVICE,
    }

    if return_annotated:
        # Convert BGR → RGB → JPEG → base64
        annotated_rgb = annotated_bgr[:, :, ::-1]
        buf = BytesIO()
        Image.fromarray(annotated_rgb).save(buf, format="JPEG", quality=88)
        payload["annotated_image"] = base64.b64encode(buf.getvalue()).decode()

    return JSONResponse(content=payload)


# ── GET /api/classes ──────────────────────────────────────────────────────────
@router.get("/classes", response_model=ClassesResponse)
async def get_classes():
    """Return the full class-name mapping from the loaded model."""
    model = get_model()
    classes = {int(k): v for k, v in model.names.items()}
    return {"classes": classes, "count": len(classes)}
