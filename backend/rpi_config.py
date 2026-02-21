"""
RPi Camera RTSP → MJPEG configuration.

All values can be overridden via environment variables.

RPi 5 + AI Camera (IMX500 / MU2444):
  - Native resolution: 4056×3040 (12 MP)
  - Recommended stream: 1920×1080 or 1280×720 via RTSP
  - Adjust RPI_FRAME_WIDTH to match your RTSP server output resolution
"""

from __future__ import annotations

import os

# ── RTSP source ───────────────────────────────────────────────────────────────
RTSP_URL: str = os.getenv("RPI_RTSP_URL", "rtsp://10.224.29.235:8554/cam")

# ── MJPEG encoding ────────────────────────────────────────────────────────────
MJPEG_FPS: int = int(os.getenv("RPI_MJPEG_FPS", "25"))
MJPEG_JPEG_QUALITY: int = int(os.getenv("RPI_JPEG_QUALITY", "85"))   # 1-100
MJPEG_FRAME_WIDTH: int = int(os.getenv("RPI_FRAME_WIDTH", "1280"))

# ── Capture (single-frame) encoding ──────────────────────────────────────────
CAPTURE_JPEG_QUALITY: int = int(os.getenv("RPI_CAPTURE_QUALITY", "95"))

# ── Reconnect behaviour ──────────────────────────────────────────────────────
RECONNECT_BASE_DELAY: float = float(os.getenv("RPI_RECONNECT_BASE_DELAY", "1.0"))
RECONNECT_MAX_DELAY: float = float(os.getenv("RPI_RECONNECT_MAX_DELAY", "30.0"))

# ── Resource limits ───────────────────────────────────────────────────────────
MAX_STREAM_CLIENTS: int = int(os.getenv("RPI_MAX_CLIENTS", "5"))
