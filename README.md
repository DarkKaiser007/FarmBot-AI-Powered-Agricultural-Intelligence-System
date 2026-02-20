# 🌿 FarmBot – AI Plant & Disease Detection

FarmBot is a **Streamlit** web application that uses a **YOLOv8n-OBB** (Oriented Bounding Box) model to detect plant species and diseases from uploaded photos or a live webcam feed.  
It runs entirely in Python – no separate server, no JavaScript frontend.

---

## Features

| Feature | Details |
|---|---|
| **Model** | YOLOv8n-OBB (`best.pt`) – 86 plant / disease classes |
| **Input** | File upload (JPEG / PNG) or live browser webcam |
| **Output** | Annotated image with OBB boxes + confidence scores |
| **Acceleration** | Apple Silicon MPS → CPU fallback |
| **UI** | Three-column Streamlit layout with Montserrat font, dark theme, animated elements |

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
├── app.py               ← Main Streamlit application
├── best.pt              ← YOLOv8n-OBB model weights
├── data.yaml            ← Class names (86 plant/disease labels)
├── Background.png       ← UI background image
├── requirements.txt     ← Python dependencies
├── README.md            ← This file
└── .gitignore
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
