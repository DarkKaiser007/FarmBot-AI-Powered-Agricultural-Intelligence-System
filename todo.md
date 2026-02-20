

# Todo List (todo.md)  

1. **[Project Setup]** Initialize project folder  
   - Create `app.py`, `requirements.txt`, and empty `assets/`, `.streamlit/config.toml`.  
   - **Acceptance:** `pip install -r requirements.txt` works; `streamlit run app.py` opens a page.  
2. **[UI Skeleton]** Basic Streamlit layout  
   - Add `st.title("FARMBOT")` and three columns: left (Analysis), center (Main), right (NPK)【34†L378-L380】.  
   - **Acceptance:** Header displays; three panels visible (empty placeholders).  
3. **[Upload Photo Flow]**  
   - In center panel, add `st.file_uploader("Upload Leaf Image")`. On upload, display image with `st.image`.  
   - **Acceptance:** Uploading an image shows it.  
4. **[Model Inference – Upload]**  
   - After upload, run `model = YOLO("best.pt")` (loaded globally) and `results = model(image)`【30†L25-L33】. Show annotated image: `st.image(results[0].plot())`.  
   - Populate left panel: extract labels from `results[0].names` and confidences from `results[0].obb` or `.boxes` for top results.  
   - **Acceptance:** After uploading, see annotated image + a list of predicted leaf + disease names with confidence (%)【30†L25-L33】.  
5. **[Live Feed Flow]**  
   - Use `st.camera_input("Take a picture")` in control bar or main panel【34†L347-L349】.  
   - On each capture, do inference as above and update display.  
   - **Acceptance:** Taking a picture via webcam shows the image and its detection (similar to upload). Test on laptop camera.  
6. **[Analysis Panel Styling]**  
   - Format the left panel: subheader, bold top result, bullet list of others. Animate update (simple fade-in via CSS).  
   - **Acceptance:** Analysis panel looks like design doc (colored header, formatted text).  
7. **[NPK Panel Implementation]**  
   - List “Nitrogen: NA”, etc., in right panel. Use `st.metric` or markdown for table look.  
   - **Acceptance:** NPK panel shows all fields with “NA”.  
8. **[Background & Theme]**  
   - Load `assets/background.jpg` via CSS (target `.stApp` background). Overlay dark gradient.  
   - Set theme in `.streamlit/config.toml` (primaryColor, fonts) or inline CSS【36†L179-L187】【32†L137-L146】. Use Montserrat for title, Poppins for text.  
   - **Acceptance:** Background image visible, dark overlay applied; fonts match specs.  
9. **[Error Handling]**  
   - Add checks: if no detections, show “No detections found” instead of errors.  
   - Limit file types/sizes (`st.file_uploader(type=['jpg','png'], max_size=8*1024*1024)`).  
   - **Acceptance:** Invalid file shows a warning; camera denial shows a message.  
10. **[Performance & Polish]**  
    - Ensure inference calls use `device="mps"` by default【40†L310-L317】. If slow, downscale image or use smaller model (yolov8n).  
    - Add `with st.spinner("Detecting..."):` during model run.  
    - **Acceptance:** Inference completes in <1s on M3 (yolov8n). UI flows smoothly.  
11. **[Testing]**  
    - Test upload and live flows end-to-end.  
    - Write simple test images and expected outputs (sanity check).  
    - **Acceptance:** All main user flows verified.  

*Future Tasks (optional):*  
- Deploy to Streamlit Cloud (need `requirements.txt`).  
- Add continuous video stream (using OpenCV loop and `st.image`).  
- Integrate real NPK data sources.

