# Tech Stack Definition (Tech Rules)  

**Project:** FARMBOT (Streamlit App with YOLOv8n-OBB)  

- **Languages:** Python 3.10+ (target latest stable on macOS). No separate frontend language (UI via Streamlit).  
- **UI Framework:** [Streamlit](https://streamlit.io/) (for quick Python web UI). Uses Python code for all UI elements.  
- **ML Framework:** [Ultralytics YOLOv8](https://docs.ultralytics.com/models/yolov8/) with the **YOLOv8n-OBB** model. This supports oriented bounding boxes (the `-obb` suffix)【26†L166-L169】.  
- **Torch/Hardware:** PyTorch with Apple MPS support on macOS. Use `device='mps'` for GPU acceleration, fallback to CPU if `torch.backends.mps.is_available()` is false【40†L310-L317】. E.g.:  
  ```python
  import torch
  device = "mps" if torch.backends.mps.is_available() else "cpu"
  model = YOLO("best.pt")
  results = model(image, device=device)
  ```  
  (Ultralytics docs example shows `device="mps"` for Apple GPUs【40†L310-L317】.)  
- **Image Handling:**  
  - **Streaming:** For live camera, use `st.camera_input` widget, which returns a file-like `UploadedFile`【34†L378-L380】. This can be passed directly to `st.image` or image-processing code (similar to `st.file_uploader`).  
  - **Uploads:** Use `st.file_uploader` for image files (JPEG/PNG).  
- **Model Files:** Include `best.pt` (YOLOv8 weights) and `data.yaml` (class labels) in root. No external API required.  
- **Dependencies (requirements.txt):**  
  ```text
  streamlit>=1.20
  ultralytics>=8.0
  torch             # (install MPS-enabled PyTorch wheel)
  opencv-python     # for video/frame capture (cv2)
  pillow            # for image I/O
  python-dotenv     # for environment config (if needed)
  ```  
- **Citations/References:**  
  - Streamlit Widgets – The `st.file_uploader` and `st.camera_input` widgets allow file and webcam input【34†L378-L380】【34†L347-L349】.  
  - YOLOv8-OBB Usage – Oriented bounding box models output rotated boxes; use `results[0].obb` instead of `results[0].boxes` for detections【30†L25-L33】【30†L43-L51】.  
  - Fonts & Theming – Streamlit’s default font is Source Sans【32†L137-L146】 but can be customized via `config.toml` or CSS.  
  - Performance – Apple MPS yields ~0.03s inference on YOLOv8x【16†L256-L264】. CPU-only is much slower (~2–3s/image【21†L1-L4】).  
  - Styles – Custom CSS can target `.stApp` to set background/animations【36†L151-L160】【36†L179-L187】.

- **Architecture:** Single-page app (`app.py`). No separate backend server; Streamlit handles routing. Static assets (background image) served via `st.markdown("<style>...")` or via `assets/`.  
- **State Management:** Use `st.session_state` for persistent settings (e.g., last mode, loaded model).  
- **Security:** Local-only; if deploying, sanitize file uploads (max size, type).  
- **Code Style:** Follow Streamlit conventions. Avoid blocking loops in main thread (use `st.empty()` for live updates). Use modular functions for inference (load model once) and UI rendering.  

---