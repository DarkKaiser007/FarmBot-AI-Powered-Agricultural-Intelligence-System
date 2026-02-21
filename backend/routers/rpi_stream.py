"""
RPi Camera RTSP → MJPEG router.

Endpoints
---------
GET  /rpi-stream          – multipart MJPEG stream
GET  /rpi-stream/capture  – single high-quality JPEG frame
GET  /rpi-stream/status   – JSON health / connection status
"""

from __future__ import annotations

import asyncio
import logging
import threading
import time
from typing import Optional

import cv2
import numpy as np
from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, Response, StreamingResponse

from rpi_config import (
    CAPTURE_JPEG_QUALITY,
    MAX_STREAM_CLIENTS,
    MJPEG_FPS,
    MJPEG_FRAME_WIDTH,
    MJPEG_JPEG_QUALITY,
    RECONNECT_BASE_DELAY,
    RECONNECT_MAX_DELAY,
    RTSP_URL,
)

logger = logging.getLogger("farmbot.rpi_stream")

router = APIRouter(tags=["rpi-stream"])


# ═══════════════════════════════════════════════════════════════════════════════
# RTSPReader – background thread that keeps an OpenCV capture alive
# ═══════════════════════════════════════════════════════════════════════════════

class RTSPReader:
    """
    Continuously reads frames from an RTSP source in a daemon thread.

    * Auto-reconnects with exponential back-off on failure.
    * Resizes frames to ``target_width`` (preserving aspect ratio).
    * Stores both a raw BGR frame (for high-quality capture) and an
      encoded JPEG (for MJPEG streaming).
    * Uses a threading.Event to notify waiters of new frames (no polling).
    * Thread-safe: multiple HTTP clients read the latest frame concurrently.
    """

    def __init__(
        self,
        url: str = RTSP_URL,
        target_width: int = MJPEG_FRAME_WIDTH,
        jpeg_quality: int = MJPEG_JPEG_QUALITY,
        target_fps: int = MJPEG_FPS,
    ) -> None:
        self.url = url
        self.target_width = target_width
        self.jpeg_quality = jpeg_quality
        self.target_fps = max(target_fps, 1)
        self.frame_interval = 1.0 / self.target_fps

        # Latest encoded JPEG frame (bytes) – protected by a lock
        self._lock = threading.Lock()
        self._jpeg_frame: Optional[bytes] = None
        self._raw_frame: Optional[np.ndarray] = None   # BGR, resized
        self._frame_id: int = 0
        self._frame_time: float = 0.0

        # Event pulsed on every new frame → avoids polling in generators
        self._new_frame_event = threading.Event()

        # Status
        self._connected = False
        self._last_error: Optional[str] = None
        self._fps: float = 0.0
        self._client_count = 0

        # Control
        self._stop_event = threading.Event()
        self._thread: Optional[threading.Thread] = None

    # ── public helpers ────────────────────────────────────────────────────────

    @property
    def connected(self) -> bool:
        return self._connected

    @property
    def client_count(self) -> int:
        return self._client_count

    def status(self) -> dict:
        return {
            "connected": self._connected,
            "rtsp_url": self.url,
            "fps": round(self._fps, 1),
            "last_error": self._last_error,
            "clients": self._client_count,
        }

    def latest_jpeg(self) -> tuple[Optional[bytes], int]:
        """Return (jpeg_bytes, frame_id)."""
        with self._lock:
            return self._jpeg_frame, self._frame_id

    def capture_jpeg(self, quality: int = CAPTURE_JPEG_QUALITY) -> Optional[bytes]:
        """Re-encode the latest raw frame at *capture* quality (higher than stream)."""
        with self._lock:
            raw = self._raw_frame
        if raw is None:
            return None
        ok, buf = cv2.imencode(".jpg", raw, [cv2.IMWRITE_JPEG_QUALITY, quality])
        return buf.tobytes() if ok else None

    def wait_for_frame(self, timeout: float = 0.5) -> bool:
        """Block until a new frame arrives (or timeout)."""
        self._new_frame_event.wait(timeout)
        self._new_frame_event.clear()
        return self._jpeg_frame is not None

    def register_client(self) -> bool:
        with self._lock:
            if self._client_count >= MAX_STREAM_CLIENTS:
                return False
            self._client_count += 1
            return True

    def unregister_client(self) -> None:
        with self._lock:
            self._client_count = max(0, self._client_count - 1)

    # ── lifecycle ─────────────────────────────────────────────────────────────

    def start(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        self._stop_event.clear()
        self._thread = threading.Thread(target=self._run, daemon=True, name="rtsp-reader")
        self._thread.start()
        logger.info("RTSP reader thread started for %s", self.url)

    def stop(self) -> None:
        self._stop_event.set()
        self._new_frame_event.set()  # unblock any waiters
        if self._thread:
            self._thread.join(timeout=5)
        logger.info("RTSP reader thread stopped")

    # ── main loop (runs in background thread) ────────────────────────────────

    def _run(self) -> None:
        delay = RECONNECT_BASE_DELAY
        while not self._stop_event.is_set():
            cap: Optional[cv2.VideoCapture] = None
            try:
                logger.info("Connecting to RTSP: %s", self.url)
                cap = cv2.VideoCapture(self.url, cv2.CAP_FFMPEG)

                # Prefer TCP transport for stability
                cap.set(cv2.CAP_PROP_FOURCC, cv2.VideoWriter_fourcc(*"H264"))
                # Request a large buffer to reduce decode lag
                cap.set(cv2.CAP_PROP_BUFFERSIZE, 1)

                if not cap.isOpened():
                    raise ConnectionError(f"Cannot open RTSP stream: {self.url}")

                self._connected = True
                self._last_error = None
                delay = RECONNECT_BASE_DELAY
                logger.info("RTSP connected")

                frame_count = 0
                t_start = time.monotonic()

                while not self._stop_event.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        logger.warning("RTSP read failed — will reconnect")
                        break

                    # Resize (preserving aspect ratio)
                    h, w = frame.shape[:2]
                    if w > self.target_width:
                        scale = self.target_width / w
                        new_w = self.target_width
                        new_h = int(h * scale)
                        frame = cv2.resize(frame, (new_w, new_h), interpolation=cv2.INTER_AREA)

                    # Encode to JPEG for MJPEG stream
                    ok_enc, buf = cv2.imencode(
                        ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
                    )
                    if ok_enc:
                        with self._lock:
                            self._jpeg_frame = buf.tobytes()
                            self._raw_frame = frame.copy()
                            self._frame_id += 1
                            self._frame_time = time.monotonic()
                        # Notify waiters
                        self._new_frame_event.set()
                        self._new_frame_event.clear()

                    # FPS tracking
                    frame_count += 1
                    elapsed = time.monotonic() - t_start
                    if elapsed >= 2.0:
                        self._fps = frame_count / elapsed
                        frame_count = 0
                        t_start = time.monotonic()

                    # Throttle to target FPS
                    time.sleep(self.frame_interval)

            except Exception as exc:
                self._last_error = str(exc)
                logger.error("RTSP error: %s", exc)
            finally:
                self._connected = False
                if cap is not None:
                    cap.release()

            if not self._stop_event.is_set():
                logger.info("Reconnecting in %.1fs …", delay)
                self._stop_event.wait(delay)
                delay = min(delay * 2, RECONNECT_MAX_DELAY)


# ── Module-level singleton ────────────────────────────────────────────────────
_reader: Optional[RTSPReader] = None


def get_reader() -> RTSPReader:
    global _reader
    if _reader is None:
        _reader = RTSPReader()
    return _reader


# ═══════════════════════════════════════════════════════════════════════════════
# FastAPI endpoints
# ═══════════════════════════════════════════════════════════════════════════════


async def _mjpeg_generator(reader: RTSPReader):
    """Async generator that yields multipart MJPEG frames."""
    boundary = b"--frame\r\n"
    last_id = -1
    try:
        while True:
            jpeg, fid = reader.latest_jpeg()
            if jpeg is not None and fid != last_id:
                yield (
                    boundary
                    + b"Content-Type: image/jpeg\r\n"
                    + f"Content-Length: {len(jpeg)}\r\n".encode()
                    + b"\r\n"
                    + jpeg
                    + b"\r\n"
                )
                last_id = fid
            # Short sleep — just enough to yield control without adding latency
            await asyncio.sleep(0.01)
    except asyncio.CancelledError:
        return


@router.get("/rpi-stream")
async def rpi_stream(request: Request):
    """
    Multipart MJPEG stream from the Raspberry Pi camera.

    Clients connect with a simple ``<img src="/rpi-stream">`` tag.
    """
    reader = get_reader()

    if not reader.register_client():
        return JSONResponse(
            status_code=503,
            content={"detail": "Max stream clients reached. Try again later."},
        )

    async def _wrapped():
        try:
            async for chunk in _mjpeg_generator(reader):
                if await request.is_disconnected():
                    break
                yield chunk
        finally:
            reader.unregister_client()

    return StreamingResponse(
        _wrapped(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/rpi-stream/capture")
async def rpi_stream_capture():
    """
    Capture a single high-quality JPEG frame from the RPi camera.

    Returns a standard ``image/jpeg`` response (not multipart).
    Used by the frontend Capture Frame button to avoid cross-origin
    canvas issues with the MJPEG stream.
    """
    reader = get_reader()

    if not reader.connected:
        return JSONResponse(
            status_code=503,
            content={"detail": "RPi stream not connected."},
        )

    jpeg = reader.capture_jpeg(quality=CAPTURE_JPEG_QUALITY)
    if jpeg is None:
        return JSONResponse(
            status_code=503,
            content={"detail": "No frame available yet."},
        )

    return Response(
        content=jpeg,
        media_type="image/jpeg",
        headers={
            "Cache-Control": "no-store",
            "Content-Length": str(len(jpeg)),
        },
    )


@router.get("/rpi-stream/status")
async def rpi_stream_status():
    """Health / status of the RTSP → MJPEG pipeline."""
    reader = get_reader()
    return JSONResponse(content=reader.status())
