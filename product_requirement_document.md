# FARMBOT — Product Requirements Document (Streamlit Edition)

## 1. Project Summary  
- **One-line:** FARMBOT is a **Streamlit-based web app** for farmers to identify plant leaves and diseases by uploading a photo or using a live webcam feed. It uses a locally-trained YOLOv8n-OBB (Oriented Bounding Box) model to analyze the image and display the results.  

## 2. Objectives & Success Metrics  
- **Key Goals:**  
  - Enable **single-image upload** and **live webcam** input for leaf disease detection.  
  - Achieve accurate plant and disease classification with the YOLOv8n-OBB model.  
  - Present results quickly (target **<1s inference per image**) and in an attractive UI for hackathon presentation.  
  - Ensure the entire app runs **locally** (no external calls) on a Mac M3 (Apple Silicon) machine.  

- **Success Metrics:**  
  - **Accuracy:** Top-1 model prediction correct on ≥85% of test images (per validation).  
  - **Latency:** Single-image inference ≤1.0 second on M3 (with MPS); live feed ≥10 FPS with YOLOv8n (see performance below).  
  - **Usability:** A demo user can upload an image or start the webcam and see results within 15 seconds.  
  - **Stability:** App runs locally without crashes; handles invalid inputs gracefully.  

## 3. Scope & Approach  
- **Scope:**  
  - Frontend and backend merged in a single **Streamlit app (`app.py`)**. No separate servers or cloud services.  
  - Uses the provided `best.pt` (YOLOv8n-OBB) and `data.yaml` (class labels).  
  - Core flows: **“Upload Photo”** (file upload) and **“Live Feed”** (webcam capture).  
  - Displays annotated image/video plus detection info and static NPK placeholders.  
  - Attractive theming (background image, custom fonts, CSS tweaks) for hackathon polish.

- **Out of scope:**  
  - Actual NPK sensor integration (values remain “NA”).  
  - Multi-user or cloud deployment.  
  - Additional ML models beyond the given YOLOv8n-OBB.  

## 4. Stakeholders  
- **Owner:** Hackathon team / you (whoever is building FARMBOT).  
- **Users:** Farmers, agronomists, students (single-user).  
- **Demo Audience:** Hackathon judges, mentors, other teams.  
- **Contributors:** You (developer/ML engineer) and any teammates handling UI or content.  

## 5. User Personas & Journeys  
- **Persona A – Farmer:**  
  1. Opens FARMBOT on laptop or tablet.  
  2. Chooses **“Upload Photo”** from dropdown.  
  3. Uploads a leaf image.  
  4. Sees the image with bounding boxes and predictions (leaf type + disease) on the left panel.  
  5. NPK panel shows placeholders (“NA”), just indicating future data.

- **Persona B – Demonstrator:**  
  1. Opens FARMBOT on laptop.  
  2. Switches to **“Live Feed”**, grants webcam access.  
  3. Points camera at a plant.  
  4. Sees live annotated video (bounding boxes) in main area.  
  5. Left panel continuously updates with latest predictions.  

## 6. YOLOv8n-OBB Model Details  
- **Model Type:** **YOLOv8n-OBB** (Oriented Bounding Box) from Ultralytics. This is an “n” (nano) variant optimized for speed. The `-obb` suffix indicates the model outputs *rotated* bounding boxes【9†L102-L110】【26†L166-L169】.  
- **Why OBB?** Oriented detection provides rotated boxes which tightly fit leaves at any angle【9†L102-L110】. This can improve accuracy over axis-aligned boxes when leaves are tilted.  
- **Classes:** Derived from `data.yaml` in the repo – e.g. “tomato_early_blight”, “potato_late_blight”, “healthy_leaf”, etc. These labels map class indices to human-readable names.  
- **Inference Usage:**  
  - Load model once at app start: `model = YOLO('best.pt')`.  
  - For each image or frame, call `results = model(image)`.  
  - **Accessing boxes:** Because this is an OBB model, use `results[0].obb` instead of `results[0].boxes`【24†L43-L51】. For example:  
    ```python
    obb_boxes = results[0].obb.xyxy  # [x1,y1,x2,y2, angle] format for each box
    ```  
  - **Annotating:** You can use `results[0].plot()` to get an image array with drawn OBB boxes【24†L25-L33】.  
  - **Device:** Run on `device = "mps"` (Apple GPU) if available, else `"cpu"`. This ensures maximum speed on your M3.  

## 7. Functional Requirements (Streamlit)  
- **Header:** “**FARMBOT**” title, bold and centered. Use a standout font (e.g. Montserrat/Exo) and a neon accent color.  
- **Layout:** Three sections in one page (using `st.columns` or similar):  
  1. **Left Panel (“Analysis”):** Shows detection results textually. Include: Plant type, Disease, Confidence, plus list of other detections. Use dynamic updating.  
  2. **Main Panel:** Displays the image or live video.  
     - In **Upload mode:** show the uploaded (and then annotated) image.  
     - In **Live mode:** show webcam feed frames annotated in real-time.  
  3. **Right Panel (“NPK Data”):** Static list of soil nutrients with values all set to “NA” (e.g. Nitrogen: NA, Phosphorous: NA, etc.).  
- **Input Controls (below main panel):** A **radio button or dropdown** to select “Upload Photo” vs “Live Feed”.  
  - If **Upload Photo** selected: show `st.file_uploader("Choose an image")`. Accept PNG/JPEG (max size ~8MB).  
  - If **Live Feed** selected: show `st.camera_input("Camera")` or a “Start Stream” button.  
- **Image Handling:**  
  - *Uploading:* When a file is chosen, display a preview instantly (using `st.image`). Then run YOLO inference and update annotated image.  
  - *Live Webcam:* Use `st.camera_input` which returns an image snapshot (as `UploadedFile`). On each snapshot (or with a loop), run YOLO and display. Optionally, use `while True: frame = cap.read()` with `st.empty()` for smoother frames.  
  - Convert outputs to displayable format with `PIL` or `OpenCV` if needed. Example from Streamlit docs:  
    > *“If `picture` is an UploadedFile from `st.camera_input`, you can immediately show it: `if picture: st.image(picture)`”*【13†L342-L349】.  
- **Model Interaction:** On each image/frame:  
  1. Run inference (`results = model(image, device=device)`).  
  2. Extract label names and confidences from `results[0].names`.  
  3. Annotate image: either use `results[0].plot()` (easiest) or draw boxes manually.  
  4. Display annotated image in main panel.  
  5. Update left panel list with predictions (e.g. “Tomato (healthy) – 92%”).  
- **Styling & UX:**  
  - Use the provided **background image** (from `assets/background.jpg`) as page background via custom CSS or `st.markdown`. Overlay a semi-transparent dark layer for readability.  
  - Fonts: Use large, bold font for title; readable sans-serif for body (e.g. Inter, Poppins).  
  - Colors: High-contrast (e.g. white text on dark overlay, neon-green highlights).  
  - Animations: Subtle (e.g. fade-in of results, progress bars for confidence). Use CSS (Streamlit allows adding CSS via `st.markdown` with HTML).  
- **Error Handling:** Display friendly messages if:  
  - No webcam access/denied.  
  - Uploaded file invalid or too large.  
  - Model load or inference fails.  

## 8. Non-Functional Requirements (Streamlit Context)  
- **Performance:**  
  - **Inference:** On YOLOv8n-OBB, expect **~100–500 ms per image** on M3’s MPS. YOLOv8n-OBB is the smallest model; even CPU-only should manage single images, though slower. For example, others report **YOLOv8x on Apple M2 took ~33 ms per image**【16†L256-L264】.  
  - **Live FPS:** With YOLOv8n and MPS, target ≥10 FPS from `st.camera_input`. If too slow, reduce frame resolution or skip frames.  
- **Reliability:** Must load model once (on startup) to avoid delays on each inference. Avoid blocking the Streamlit main thread: process images quickly or in cached session state.  
- **Privacy:** All processing is local. No external API calls. Explicitly mention this in UI (“Image is processed locally”).
- **Accessibility:** High contrast and scalable text. Ensure all UI controls are keyboard-navigable (Streamlit by default is fairly accessible).  
- **Compatibility:**  
  - **Python:** ≥3.10 (required by ultralytics & torch MPS).  
  - **Torch:** Install a version that supports Apple MPS (e.g. PyTorch 2.x+).  
  - **Streamlit:** Latest version (1.20+).  
  - **Libraries:** `ultralytics`, `opencv-python`, `Pillow`, `streamlit`.  
  - **Fonts/Assets:** Include any custom font or icon files in `assets/` if not using CDN.  

## 9. File Structure & Runtime Dependencies  
Recommended structure inside `/farmbot` folder:

```
farmbot/
├─ app.py                # Main Streamlit app
├─ best.pt               # YOLOv8n-OBB weights (downloaded from training)
├─ data.yaml             # Class labels file
├─ assets/
│   ├─ background.jpg    # Page background image
│   └─ fonts/            # (Optional) custom fonts
├─ requirements.txt      # e.g. streamlit, ultralytics, torch, opencv-python, pillow
├─ README.md             # Setup & run instructions
├─ PRD.md                # (This document)
├─ DESIGN_DOCUMENT.md    # (Design specs)
├─ TECH_RULES.md         # (Tech stack guidelines)
└─ todo.md               # (Task list)
```

- **Main code (`app.py`):** Contains Streamlit UI and logic. On run, Streamlit serves the app.  
- **Dependencies (`requirements.txt`):** Must include:  
  - `streamlit` (UI framework)  
  - `ultralytics` (for `YOLO` class)  
  - `torch` (PyTorch with MPS support)  
  - `opencv-python` (for any frame processing, optional)  
  - `pillow` (for image handling)  
  - (Optionally) `python-dotenv` if using a `.env` file for settings.  
- **Assets:** Background and optional UI images.  
- **README.md:** Provide instructions (e.g. create venv, install, `streamlit run app.py`).  
- **.gitignore:** Exclude `*.pyc`, `__pycache__/`, `venv/`, `.*`, etc.  

**Run Instructions:**  
1. **Setup:** On macOS M3 with Python3.10+, create a virtual environment.  
2. **Install dependencies:** `pip install -r requirements.txt`. Ensure PyTorch installed supports MPS (e.g. `pip install torch torchvision` from official Mac wheels).  
3. **Add model files:** Place `best.pt` and `data.yaml` in the project root.  
4. **Run app:** `streamlit run app.py`.  
5. **Access:** Open the local URL (usually `http://localhost:8501`).  

## 10. Acceptance Criteria  
- **Upload Flow:**  
  - Uploading a valid image displays it and returns at least one detection (with label and confidence).  
  - Annotated image and text results appear in ≤1s per image (on MPS).  
- **Live Flow:**  
  - Starting the webcam shows a live feed with YOLO boxes.  
  - The app processes frames at ≥8 FPS (with YOLOv8n on MPS).  
  - Predictions update on the left panel as the camera moves.  
- **UI Elements:**  
  - Title “FARMBOT” is prominently visible.  
  - The dropdown/radio for Upload vs Live works.  
  - The left “Analysis” panel correctly lists predictions (including confidences).  
  - The right “NPK Data” panel shows all nutrient fields with “NA”.  
  - Background image is loaded and content is readable (dark overlay applied).  
- **Stability:** No crashes when switching modes or on bad input.  
- **Responsiveness:** The layout adapts reasonably on different screen sizes (Streamlit’s default column stacking).  

## 11. Risks & Mitigations  
- **Slow Inference on CPU:** If MPS is unavailable or for larger models, inference may lag (~2–3 sec/image【21†L1-L4】). *Mitigation:* Use YOLOv8n (small model), enable MPS (`device="mps"`), or reduce image size.  
- **Webcam Permissions:** If the user denies camera access, the live mode will fail. *Mitigation:* Catch exceptions and show an error (“Webcam access denied”).  
- **UI Readability:** Background image might reduce contrast. *Mitigation:* Use a semi-transparent overlay and test on projector display.  
- **Resource Usage:** Streamlit holds state between runs; a memory leak could accumulate frames. *Mitigation:* Periodically clear cache (`st.cache_data`) or restart inference objects if needed.  
- **Ultralytics Version:** Streamlit code must use a YOLOv8 version that supports `.obb`. Ensure `ultralytics` package is up-to-date.  

## 12. Demo Checklist (Hackathon)  
- **Model Ready:** Confirm `best.pt` (YOLOv8n-OBB) loads with Ultralytics and outputs detections (test via small script).  
- **Streamlit App:** Run `streamlit run app.py`, check UI loads: title, upload/live selector, blank placeholders.  
- **Upload Test:** Upload sample leaf images; verify annotated image and left panel text.  
- **Live Test:** Start webcam; verify continuous bounding boxes.  
- **Styling:** Background visible, title and panels styled (fonts, colors).  
- **Error Cases:** Try a non-image file or no webcam; verify error messages.  
- **Performance:** Note inference time on M3. Ensure demo has at least 1-2 seconds per image or higher FPS live.  

Each of the above should pass without critical issues.  

**Sources & References:** Details above incorporate Ultralytics documentation on YOLOv8-OBB (oriented detection)【9†L102-L110】【26†L166-L169】, Streamlit API examples【13†L342-L349】, and community feedback on YOLOv8 inference speeds【16†L256-L264】【21†L1-L4】. These informed the architecture and requirements tailored for a Streamlit-based implementation.