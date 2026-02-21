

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

---

## RPi Cam Feature – Tasks & Testing Checklist

12. **[Backend – RTSP Config]** Add `rpi_config.py` with env-var-driven settings for RTSP URL, FPS, JPEG quality, reconnect params, and max clients.  
    - **Acceptance:** `RPI_RTSP_URL` env var overrides the default; all values are type-checked.  

13. **[Backend – MJPEG Endpoint]** Implement `GET /rpi-stream` in `routers/rpi_stream.py`.  
    - Background `RTSPReader` thread connects to RTSP, reads frames, resizes, encodes to JPEG.  
    - Auto-reconnect with exponential backoff; never crashes the server.  
    - Multipart MJPEG response stream; supports up to `MAX_STREAM_CLIENTS` concurrent clients.  
    - **Acceptance:** `curl http://localhost:8000/rpi-stream` returns multipart JPEG data when Pi is online. Browser `<img>` tag shows live video.  

14. **[Backend – Stream Status]** Implement `GET /rpi-stream/status` endpoint.  
    - Returns JSON: `{ connected, rtsp_url, fps, last_error, clients }`.  
    - **Acceptance:** Endpoint returns correct status for online/offline Pi.  

15. **[Backend – Lifecycle]** Start `RTSPReader` on server startup; stop on shutdown. Register router in `main.py`.  
    - **Acceptance:** Server boots without errors; `/rpi-stream/status` is reachable at startup.  

16. **[Frontend – RPi Cam Tab]** Add "RPi Cam" as a third tab in `ImageUpload.tsx`.  
    - Shows MJPEG stream via `<img src="/rpi-stream">`.  
    - "RPi stream unavailable" banner with Retry button when stream is down.  
    - **Acceptance:** Selecting RPi Cam tab shows live feed (or unavailable message).  

17. **[Frontend – Capture Frame]** Add Capture Frame button on RPi Cam view.  
    - Freezes current frame, draws onto canvas, converts to `File`, calls same `onFileSelected` handler as Upload/Camera.  
    - After capture, "Resume Stream" button returns to live view.  
    - **Acceptance:** Clicking Capture triggers YOLO inference; annotated result and Detection Panel update correctly.  

18. **[Integration Test]** End-to-end: Pi online → RPi Cam tab → live frames → Capture → inference result → annotated image + labels.  
    - **Acceptance:** Full flow works without page refresh. Switching tabs doesn't leave zombie connections.  

19. **[Docs]** Update README with RPi config table, env vars, testing steps, and known limitations.  
    - **Acceptance:** README contains all RPi-related documentation.  

