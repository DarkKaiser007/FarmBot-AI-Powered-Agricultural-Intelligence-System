# 🌿 FarmBot – AI Plant & Disease Detection

FarmBot is a **Streamlit** web application that uses a **YOLOv8n-OBB** (Oriented Bounding Box) model to detect plant species and diseases from uploaded photos or a live webcam feed.  
It runs entirely in Python – no separate server, no JavaScript frontend.

---

## Features

| Feature | Details |
|---|---|
| **Model** | YOLOv8n-OBB (`best.pt`) – 86 plant / disease classes |
| **Input** | File upload (JPEG / PNG), live browser webcam, or RPi camera (RTSP → MJPEG) |
| **Output** | Annotated image with OBB boxes + confidence scores |
| **Acceleration** | Apple Silicon MPS → CPU fallback |
| **UI** | Three-column layout with dark theme, animated elements |
| **RPi Cam** | Live MJPEG stream from Raspberry Pi; click Capture Frame to analyse |

---

## Quick Start

### 1. Prerequisites

- Python **3.10+**
- macOS with Apple Silicon (M1 / M2 / M3) *recommended*; works on Intel Mac and Linux too.
- PyTorch **≥ 2.2** (MPS support built-in on macOS ≥ 12.3)

### 2. Clone / download

```bash
# If using git
git clone <your-repo-url>
cd Farmbot
```

### 3. Create a virtual environment (recommended)

```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

> **Apple Silicon note:** PyTorch ships with MPS support out of the box since v1.12.  
> Verify MPS is available:
> ```python
> import torch; print(torch.backends.mps.is_available())  # should print True
> ```

### 5. Run the app

```bash
streamlit run app.py
```

The app opens automatically in your default browser at `http://localhost:8501`.

---

## Project Structure

```
Farmbot/
├── app.py               ← Streamlit application (legacy)
├── best.pt              ← YOLOv8n-OBB model weights
├── requirements.txt     ← Python dependencies (Streamlit app)
├── README.md            ← This file
├── backend/             ← FastAPI backend
│   ├── main.py          ← App entry point
│   ├── model.py         ← YOLO model singleton
│   ├── schemas.py       ← Pydantic models
│   ├── rpi_config.py    ← RPi camera / RTSP configuration
│   └── routers/
│       ├── detection.py ← POST /api/detect
│       └── rpi_stream.py← GET /rpi-stream (MJPEG)
├── FarmBotFrontend/     ← React + Vite frontend
│   └── src/
│       ├── App.tsx
│       ├── components/
│       │   └── ImageUpload.tsx  ← Upload / Camera / RPi Cam tabs
│       └── lib/
│           ├── api.ts   ← Backend API helpers
│           └── types.ts ← TypeScript interfaces
└── .venv/               ← Python virtual environment
```

---

## How It Works

1. **Model loading** – `YOLO(best.pt)` is called once at startup via `@st.cache_resource`.  
2. **Device selection** – `torch.backends.mps.is_available()` selects MPS; falls back to CPU.  
3. **Inference** – `results = model(image, device=DEVICE, imgsz=640)` runs the OBB model.  
4. **OBB parsing** – Detection boxes are read from `results[0].obb` (not `.boxes`).  
5. **Annotation** – `results[0].plot()` returns a BGR numpy array with drawn boxes.  
6. **Display** – The annotated image is shown in Streamlit's centre column; predictions appear in the left column.

---

## Performance

| Hardware | Approx. inference time |
|---|---|
| Apple M3 (MPS) | ~300 – 600 ms per image |
| Apple M1 (MPS) | ~500 – 900 ms per image |
| CPU (modern)   | 1 – 2 s per image |

---

## License

MIT © 2026 – Massachusetts Institute of Technology

---

## RPi Camera Configuration

The RPi Cam feature connects to a Raspberry Pi running an RTSP server (e.g. `mediamtx` or `v4l2rtspserver`).

### Environment Variables

| Variable | Default | Description |
|---|---|---|
| `RPI_RTSP_URL` | `rtsp://10.224.29.235:8554/cam` | RTSP stream URL |
| `RPI_MJPEG_FPS` | `15` | Target frame rate for MJPEG output |
| `RPI_JPEG_QUALITY` | `70` | JPEG encoding quality (1–100) |
| `RPI_FRAME_WIDTH` | `640` | Max frame width (aspect ratio preserved) |
| `RPI_RECONNECT_BASE_DELAY` | `1.0` | Initial reconnect delay (seconds) |
| `RPI_RECONNECT_MAX_DELAY` | `30.0` | Max reconnect delay (seconds) |
| `RPI_MAX_CLIENTS` | `5` | Max concurrent MJPEG stream clients |

### Testing Locally

```bash
# 1. Start backend (with custom RTSP URL if needed)
RPI_RTSP_URL=rtsp://your-pi-ip:8554/cam uvicorn backend.main:app --reload --port 8000

# 2. Verify stream in browser
open http://localhost:8000/rpi-stream          # should show MJPEG frames
curl http://localhost:8000/rpi-stream/status   # JSON status

# 3. Start frontend
cd FarmBotFrontend && bun dev
```

### Known Limitations

- If the Pi is offline, the stream shows "RPi stream unavailable" with a retry button.
- MJPEG is not as bandwidth-efficient as H.264; suitable for LAN use.
- Maximum of 5 concurrent browser clients by default (configurable via `RPI_MAX_CLIENTS`).
