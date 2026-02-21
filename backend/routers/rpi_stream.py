"""
RPi Camera RTSP → MJPEG router.

Endpoints
---------
GET  /rpi-stream          – multipart MJPEG stream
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
from fastapi.responses import JSONResponse, StreamingResponse

from rpi_config import (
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
    * Encodes each frame as JPEG and stores the latest bytes.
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
        self.frame_interval = 1.0 / max(target_fps, 1)

        # Latest encoded JPEG frame (bytes) – protected by a lock
        self._lock = threading.Lock()
        self._frame: Optional[bytes] = None
        self._frame_time: float = 0.0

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

    def latest_frame(self) -> Optional[bytes]:
        with self._lock:
            return self._frame

    def register_client(self) -> bool:
        """Register a new streaming client; returns False if limit reached."""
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
                if not cap.isOpened():
                    raise ConnectionError(f"Cannot open RTSP stream: {self.url}")

                self._connected = True
                self._last_error = None
                delay = RECONNECT_BASE_DELAY  # reset back-off
                logger.info("RTSP connected")

                frame_count = 0
                t_start = time.monotonic()

                while not self._stop_event.is_set():
                    ok, frame = cap.read()
                    if not ok:
                        logger.warning("RTSP read failed — will reconnect")
                        break

                    # Resize
                    h, w = frame.shape[:2]
                    if w > self.target_width:
                        scale = self.target_width / w
                        frame = cv2.resize(
                            frame,
                            (self.target_width, int(h * scale)),
                            interpolation=cv2.INTER_AREA,
                        )

                    # Encode to JPEG
                    ok_enc, buf = cv2.imencode(
                        ".jpg", frame, [cv2.IMWRITE_JPEG_QUALITY, self.jpeg_quality]
                    )
                    if ok_enc:
                        with self._lock:
                            self._frame = buf.tobytes()
                            self._frame_time = time.monotonic()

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
    try:
        prev_frame: Optional[bytes] = None
        while True:
            frame = reader.latest_frame()
            if frame is not None and frame is not prev_frame:
                yield (
                    boundary
                    + b"Content-Type: image/jpeg\r\n"
                    + f"Content-Length: {len(frame)}\r\n".encode()
                    + b"\r\n"
                    + frame
                    + b"\r\n"
                )
                prev_frame = frame
            await asyncio.sleep(1.0 / max(MJPEG_FPS, 1))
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
                # Check if client disconnected
                if await request.is_disconnected():
                    break
                yield chunk
        finally:
            reader.unregister_client()

    return StreamingResponse(
        _wrapped(),
        media_type="multipart/x-mixed-replace; boundary=frame",
    )


@router.get("/rpi-stream/status")
async def rpi_stream_status():
    """Health / status of the RTSP → MJPEG pipeline."""
    reader = get_reader()
    return JSONResponse(content=reader.status())
