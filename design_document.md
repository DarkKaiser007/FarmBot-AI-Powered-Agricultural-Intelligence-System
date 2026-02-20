# FARMBOT — Design Document (Streamlit Web App)

This document specifies the UI/UX design for FARMBOT as a **Streamlit** application. It translates the PRD requirements into concrete interface components, layout, styling, and interaction details.

---

## 1. Design Inspiration & Theme

- **Theme:** An **agri-tech** aesthetic that combines modern UI with earthy tones. Use a full-screen **farm background image** (provided) with a dark gradient overlay for contrast.
- **Color Palette:** Predominantly dark/grey background (#0F2027 – #203A43 gradients) with **neon green** (#39FF14) or bright blue accents for buttons and highlights.
- **Typography:**  
  - **Title Font:** Montserrat ExtraBold or Exo 2 Black for “FARMBOT” headline. Large size (e.g. 48–64px) with letter spacing.  
  - **Body Font:** Poppins or Inter (sans-serif) for easy reading. Default Streamlit uses “Source Sans”【32†L137-L146】, but we will override via theme or CSS to use our chosen fonts.  
- **Visual Style:**  
  - Glassmorphism panels (semi-transparent dark cards with blur).  
  - Subtle neon/white text glow for titles and key labels.  
  - Animated effects (e.g. fade-in, slide) for results display (achieved via CSS inside `st.markdown`).  
- **Animations:** Gentle transitions for panel entry. For example, load analysis panel with a quick fade-in (CSS `opacity` transition).  
- **Accessibility:** Ensure high contrast text over background (WCAG guidelines)【38†L70-L73】. Use color picker or theme with WCAG-contrast-checked colors. Alt-text on images (e.g. “Annotated leaf image”). Keyboard focus on controls (Streamlit ensures basic accessibility).

---

## 2. Overall Layout (Responsive 3-Column)

The main page is a **single screen** with a three-column arrangement, implemented via Streamlit’s `st.columns`. On wider viewports, it appears as three side-by-side panels; on narrow/mobile, Streamlit will stack them. Layout details:

```
+--------------------------------------------------------------+
|                          FARMBOT (Header)                    |
+--------------------------------------------------------------+
| Analysis Panel |     Main Panel     |    NPK Panel           |
|   (left)       |   (center)         |   (right)              |
+--------------------------------------------------------------+
|                Control Bar (mode selector, upload)           |
+--------------------------------------------------------------+
```

- **Header:** Centered “FARMBOT” title across full width (use `st.title`).  
- **Left Panel (“Analysis”):**  
  - **Width:** ~25% page width (narrow column).  
  - **Contents:** List of latest model predictions. Use `st.subheader` for “Leaf & Disease Analysis”. Below that:  
    - Top prediction (plant + disease name, bold).  
    - Confidence bar (can use `st.progress(confidence)` or a custom graphic).  
    - Additional predictions (lower confidences) as bullet list or markdown.  
    - Example:  
      ```
      **Tomato – Early Blight** (92%)  
      - Tomato – Late Blight (85%)  
      - Potato – Late Blight (60%)
      ```  
  - **Style:** Glass card (dark semi-transparent background, rounded corners, inner padding).  
  - **Dynamic behavior:** On new inference, panel content updates (use `st.empty()` or session state to refresh smoothly).   
- **Center Panel (Main Interaction Area):**  
  - **Width:** ~50% page width.  
  - **Contents:**  
    - **Image/Video Display:** Placeholder box with outline (when no input). Once an image is uploaded or webcam active, shows the image/frame with YOLO bounding boxes drawn. Use `st.image(...)` to display a PIL/numpy array.  
    - Optional: show FPS or “Processing…” spinner while inferring. Example: use `with st.spinner("Analyzing image..."):` around model call.  
  - **States:**  
    1. *Idle:* Show an icon or text (“Upload an image or start camera”).  
    2. *Upload Mode:* Show uploaded image immediately, then replace with annotated result.  
    3. *Live Mode:* Show `st.empty()` updated with `st.image(frame_array)` each loop iteration.  
  - **Background:** Transparent within the card.  
- **Right Panel (“NPK Data”):**  
  - **Width:** ~25% page width.  
  - **Contents:** Title “Soil Nutrient Data”.  
    - Rows for **Nitrogen**, **Phosphorous**, **Potassium**, **pH**, **Moisture**.  
    - Values all display “NA” initially.  
    - Display each as `<b>Nitrogen:</b> NA` (markdown or `st.write`).  
    - Could use `st.metric` with label+value for a polished look.  
  - **Style:** Similar glass card as Analysis panel. Gray text for “NA” to indicate placeholders.  
  - **Note:** These are static placeholders for now, matching PRD.  

- **Control Bar (Bottom Row):**  
  - Spans across all columns (use `st.columns(1)` or simply place after columns).  
  - **Components:**  
    - **Mode Selector:** `st.radio` or `st.selectbox` with options “Upload Photo” / “Live Feed”.  
    - **Upload Button / Camera:**  
       - If “Upload” mode: show `st.file_uploader("Choose a leaf image", type=['jpg','png'])`.  
       - If “Live” mode: show a **Start Stream** / **Stop Stream** button (or directly use `st.camera_input`).  
         - Using `st.camera_input`: clicking opens webcam. (Docs: `st.camera_input` returns an UploadedFile which can be directly fed to `st.image`【34†L378-L380】【34†L347-L349】.)  
    - **Styling:** Buttons and selector use accent color. Use `st.columns` within the control bar to align items side-by-side.  

*Responsive Behavior:* On small screens (<600px), Streamlit will stack columns: Analysis (top), Main (middle), NPK (bottom). Ensure layouts still logical: mobile may use `st.expander` or accordion style if needed to collapse panels (advanced).

---

## 3. UI Components & Interactions

- **Title (Header):**  
  - Use `st.markdown(f"<h1 style='...'>FARMBOT</h1>", unsafe_allow_html=True)` or config theming.  
  - Center-align via CSS (e.g. `.stApp h1 {text-align: center;}`).  
  - Give a slight shadow or glow effect with CSS for standout.  

- **Image Upload:**  
  - `st.file_uploader`: displays a simple file picker (default widget).  
  - Accept only JPG/PNG (set `type=['jpg','png']`). Max size ~8MB (configurable).  
  - After selection, show preview: `st.image(uploaded_file, width=400)`.  
  - On file drop, trigger inference call. Use `st.spinner()` around `YOLO` call for feedback.  
  - After processing, replace preview with annotated image (`numpy` array from `results[0].plot()`).  
  - **Example snippet:**  
    ```python
    file = st.file_uploader("Upload Leaf Image", type=["jpg","png"])
    if file:
        image = Image.open(file)
        st.image(image, caption="Uploaded Image")
        results = model(image)
        annotated = results[0].plot()
        st.image(annotated, caption="Detection Result")
    ```  

- **Live Camera Input:**  
  - Use `st.camera_input("Live Capture")`. This widget asks for webcam permission.  
  - The returned object is an `UploadedFile` (file-like)【34†L378-L380】. On each access, you can treat it like an image.  
  - Streamlit does not natively do continuous 30 FPS video, but you can simulate by re-running the script on each frame if needed (or use a loop with `st.empty()`). A simpler approach: user clicks “Take Photo” repeatedly (each snapshot triggers inference).  
  - In live mode: after each snapshot, display it and results as above. Example:  
    ```python
    picture = st.camera_input("Take a picture")
    if picture:
        st.image(picture, caption="Live Snapshot")
        results = model(picture)
        st.image(results[0].plot(), caption="Live Detection")
    ```  
    (This matches Streamlit doc sample of `if picture: st.image(picture)`【34†L347-L349】.)  
  - **Workaround for actual video:** For more continuous feel, use OpenCV to grab frames in a loop and update with `st.image`, but this may lag.  

- **Analysis Panel:**  
  - Use Markdown or `st.write` to list results. For dynamic updates, consider `placeholder = st.empty()`, then `placeholder.write(...)` after inference.  
  - Show each detection as text. E.g. `st.metric(label=name, value=f"{conf*100:.0f}%")` for top result.  
  - Example:  
    ```python
    st.subheader("Leaf & Disease Analysis")
    if results:
        top = results[0].names[int(results[0].boxes.cls[0])]
        conf = results[0].boxes.conf[0]
        st.write(f"**{top}:** {conf:.2%}")
        for box in results[0].boxes[1:]:
            cls = int(box.cls[0]); c = box.conf[0]
            st.write(f"- {results[0].names[cls]} ({c:.2%})")
    ```  
  - This uses the YOLO results lists to fill panel. (For OBB, use `results[0].obb` similarly.)  

- **NPK Panel:**  
  - Use `st.subheader("Soil Nutrient Data")`.  
  - Simply `st.write("**Nitrogen:** NA")`, etc., for each. Alternatively use a loop over keys.  
  - Future: could replace NA with real data.  

- **Feedback & Loading:**  
  - During model run, use `with st.spinner("Detecting..."):` or `st.progress`.  
  - Optionally show an estimate (e.g. using Python’s `time` to measure inference).  

---

## 4. Styling & Theming

- **Streamlit Theming:**  
  - **Colors:** Set primaryColor, backgroundColor, etc., via `config.toml` theme (or inline CSS). For example, `primaryColor: "#39FF14"`, `backgroundColor: "#0f2027"`, `textColor: "#FFFFFF"`.  
  - **Fonts:** Use Streamlit’s theming to override fonts【32†L137-L146】. Example in `.streamlit/config.toml`:  
    ```
    [theme]
    font = "sans-serif"        # Use Source Sans or link a Google Font
    headingFont = "sans-serif"
    baseFontSize = 16
    ```
    To use custom fonts like Montserrat, either import via HTML `<link>` or place font files in `assets/` and reference them with CSS.  
- **Background & CSS:**  
  - Use the given background image in `assets/background.jpg`. Inject CSS to set it as page background:  
    ```css
    .stApp {
        background: url("/assets/background.jpg") no-repeat center center fixed;
        background-size: cover;
    }
    ```
    (See Streamlit forum example for injecting CSS into `.stApp`【36†L151-L160】.)  
  - Overlay a dark gradient: add an extra CSS layer or use a semi-transparent full-screen div. For simplicity, one can stack a dark translucent gradient on top of the image in the same CSS.  
  - **Custom CSS injection:** Open a `<style>` block with `st.markdown(f'<style>{css}</style>', unsafe_allow_html=True)`【36†L179-L187】.  
- **Cards and Panels:**  
  - Wrap column content in a light box: e.g.  
    ```css
    .myCard {
      background: rgba(0,0,0,0.5);
      border-radius: 15px;
      padding: 20px;
      margin: 10px 0;
    }
    ```
    And use `st.markdown` with classes for left and right panels.  
  - Use subtle drop shadows (`box-shadow`) or border to distinguish panel.  
- **Buttons & Controls:**  
  - Accent color for buttons (Streamlit’s `primaryColor` controls button color).  
  - Hover states: default handled by browser/Streamlit.  
- **Animations:**  
  - Slide-in or fade-in for elements: use CSS `transition: opacity 0.5s` on the panel containers.  
  - Progress bars: `st.progress()` has built-in animation.  
  - Hover effect on upload area (optional): slight scale-up.  
- **Icons:**  
  - Use emoji or simple icons (via markdown or st.image) to illustrate (e.g., camera icon on Live Feed button).  

---

## 5. Interactions & Microinteractions

- **Mode Switching:** When toggling between Upload vs Live, dynamically show/hide the relevant input widget. Use `st.session_state` to remember last mode if needed.  
- **Hover & Focus:** Ensure high-contrast focus highlight on selection controls (Streamlit default is okay).  
- **Loading Feedback:**  
  - Show `st.spinner` with custom message (“Analyzing...”) during inference.  
  - Optionally display progress bar if doing multi-step (not needed here).  
  - On completion, show a checkmark icon or green indicator.  
- **Result Feedback:** Use animations for text insertion (e.g., `alpha` fade) by re-rendering with CSS transitions.  
- **Responsive Adjustments:** Test on tablet/mobile view. Possibly collapse NPK panel under Analysis or turn them into accordions (`st.expander`).

---

## 6. Accessibility

- **Contrast:** Use a WCAG AA/AAA color scheme【38†L70-L73】: e.g. white text (#FFFFFF) on dark overlay. Confirm using an online contrast checker (WCAG ratio ≥4.5:1 for normal text).  
- **Fonts:** Minimum 16px base font. Clear, legible (no handwritten or script fonts).  
- **Labels:** All input widgets have labels (e.g. “Upload Leaf Image”, “Live Capture”).  
- **Alt-Text:** Provide alt text for images/plots. Example: `st.image(image, caption="Annotated leaf photo")`.  
- **Keyboard:** By default Streamlit allows tab navigation. Ensure custom elements (if any) also support it.  
- **Color-blind Friendly:** Don’t rely on color alone (use icons/text). For confidence, include percentage number.  

---

## 7. Assets & Implementation Notes

- **Assets Folder:**  
  - `/assets/background.jpg` – full-screen background image.  
  - Any custom font files (if not using Google CDN) in `/assets/fonts/`.  
- **Streamlit-Specific:**  
  - Use `st.columns([1,2,1])` to get the 3-column layout.  
  - For custom CSS, create a `styles.css` and load it with:  
    ```python
    with open("assets/styles.css") as f:
        st.markdown(f"<style>{f.read()}</style>", unsafe_allow_html=True)
    ```  
  - Example CSS to make header transparent over background (from forum):  
    ```css
    .stApp > header { background-color: transparent; }
    ```  
  - The `.stApp` element can be styled (see forum example)【36†L151-L160】.  
- **Images Display:**  
  - After YOLO inference, get the annotated image via `results[0].plot()`【30†L25-L33】. This returns a NumPy array or PIL image ready for `st.image`.  
  - If using `st.image(np_arr, use_column_width=True)`, it auto-scales.  
- **Model Output Handling:**  
  - We use an OBB model: retrieve detections from `results[0].obb` (oriented boxes)【30†L43-L51】. Iterate `for box in results[0].obb:` to list classes and confidences.  
  - For example:  
    ```python
    for obb_box in results[0].obb.xyxy:
        cls_idx = int(obb_box.cls)
        label = results[0].names[cls_idx]
        conf = float(obb_box.conf)
        st.write(f"- {label} ({conf:.0%})")
    ```  
- **Fonts Loading:**  
  - If using Google Fonts (Montserrat, Poppins), embed `<link>` in `st.markdown`. Alternatively, download TTF and set via theme config【32†L137-L146】.  
- **Testing:**  
  - Check UI on different screen sizes.  
  - Validate that file upload and camera flows produce images & detections as expected.  
  - Confirm that CSS is applied (e.g., background, card styles).  

---

### References

- Streamlit widgets and examples (camera input, file uploader)【34†L378-L380】【34†L347-L349】.  
- YOLOv8 OBB output usage (use `.plot()` for annotated image; use `.obb` for detection boxes)【30†L25-L33】【30†L43-L51】.  
- Streamlit theming & fonts (default is Source Sans, customizable via config)【32†L137-L146】.  
- Custom CSS injection into `.stApp` for background/animations【36†L151-L160】【36†L179-L187】.  
- Color contrast/WCAG guidelines for accessibility【38†L70-L73】.

