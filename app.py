"""
FarmBot – Plant & Disease Detection App
========================================
Run Instructions:
    pip install -r requirements.txt
    streamlit run app.py

Architecture:
    - Streamlit (single-file web UI)
    - YOLOv8n-OBB via Ultralytics (best.pt)
    - Apple Silicon MPS acceleration (falls back to CPU)
    - Three-column layout: [Left: predictions | Centre: image | Right: NPK]
"""

# ─────────────────────────────────────────────────────────────────────────────
# Imports
# ─────────────────────────────────────────────────────────────────────────────
import base64
import pathlib
import traceback
from io import BytesIO

import numpy as np
import streamlit as st
import torch
from PIL import Image
from ultralytics import YOLO

# ─────────────────────────────────────────────────────────────────────────────
# Page configuration  (must be first Streamlit call)
# ─────────────────────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="FarmBot",
    page_icon="🌿",
    layout="wide",
    initial_sidebar_state="collapsed",
)

# ─────────────────────────────────────────────────────────────────────────────
# Paths
# ─────────────────────────────────────────────────────────────────────────────
BASE_DIR       = pathlib.Path(__file__).parent
MODEL_PATH     = BASE_DIR / "best.pt"
BG_IMAGE_PATH  = BASE_DIR / "Background.png"
DATA_YAML_PATH = BASE_DIR / "data.yaml"

# ─────────────────────────────────────────────────────────────────────────────
# Device selection – prefer MPS (Apple Silicon) → CPU
# ─────────────────────────────────────────────────────────────────────────────
def _select_device() -> str:
    if torch.backends.mps.is_available() and torch.backends.mps.is_built():
        return "mps"
    return "cpu"

DEVICE = _select_device()

# ─────────────────────────────────────────────────────────────────────────────
# Model – loaded once and cached across reruns via st.cache_resource
# ─────────────────────────────────────────────────────────────────────────────
@st.cache_resource(show_spinner="Loading FarmBot model…")
def load_model() -> YOLO:
    """Load YOLOv8n-OBB model weights once at startup."""
    model = YOLO(str(MODEL_PATH))
    # warm-up: run a dummy pass so the first real inference is fast
    dummy = np.zeros((640, 640, 3), dtype=np.uint8)
    model(dummy, device=DEVICE, imgsz=640, verbose=False)
    return model

model: YOLO = load_model()

# ─────────────────────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────────────────────
def img_to_base64(path: pathlib.Path) -> str:
    """Return a base-64-encoded string for local image files."""
    with open(path, "rb") as f:
        return base64.b64encode(f.read()).decode()


def pil_from_upload(uploaded_file) -> Image.Image:
    """Convert a Streamlit UploadedFile to a PIL Image (RGB)."""
    return Image.open(BytesIO(uploaded_file.read())).convert("RGB")


def run_inference(pil_image: Image.Image):
    """
    Run YOLOv8-OBB inference on a PIL image.

    Returns
    -------
    annotated_bgr : np.ndarray  – BGR image with bounding boxes drawn
    detections    : list[dict]  – [{'label': str, 'conf': float}, …]
    """
    # Resize to 640 for speed while preserving aspect ratio
    pil_image.thumbnail((640, 640), Image.LANCZOS)
    img_np = np.array(pil_image)  # RGB numpy array

    results = model(img_np, device=DEVICE, imgsz=640, verbose=False)
    result  = results[0]

    # Annotated image (BGR numpy array from Ultralytics)
    annotated_bgr = result.plot()

    # Parse OBB detections
    detections: list[dict] = []
    obb = result.obb  # OrientedBoundingBox object
    if obb is not None and len(obb) > 0:
        cls_ids  = obb.cls.cpu().numpy().astype(int)
        confs    = obb.conf.cpu().numpy()
        names    = model.names  # dict {int: str}
        for cls_id, conf in zip(cls_ids, confs):
            detections.append({
                "label": names.get(cls_id, f"Class {cls_id}"),
                "conf":  float(conf),
            })
        # Sort by confidence descending
        detections.sort(key=lambda d: d["conf"], reverse=True)

    return annotated_bgr, detections


def parse_detection_label(label: str) -> tuple[str, str]:
    """
    Heuristically split a compound label like 'Tomato___Early_blight_leaf'
    into (plant, condition).  Falls back gracefully.
    """
    label = label.replace("___", " – ").replace("_", " ")
    if " – " in label:
        parts = label.split(" – ", 1)
        return parts[0].strip(), parts[1].strip()
    # Try to split at first disease keyword
    for keyword in (" leaf", " fruit", " mold", " rust", " spot", " blight",
                    " mites", " rot", " scab", " mildew", " smut", " streak"):
        idx = label.lower().find(keyword)
        if idx != -1:
            return label[:idx].strip(), label[idx:].strip()
    return label, "N/A"


# ─────────────────────────────────────────────────────────────────────────────
# CSS / Styling
# ─────────────────────────────────────────────────────────────────────────────
def inject_css() -> None:
    """Inject global CSS: background, Google Fonts, layout tweaks."""
    bg_b64 = img_to_base64(BG_IMAGE_PATH) if BG_IMAGE_PATH.exists() else ""
    bg_css = (
        f"background-image: linear-gradient(rgba(0,0,0,0.62), rgba(0,0,0,0.62)), "
        f"url('data:image/png;base64,{bg_b64}');"
        if bg_b64 else
        "background: #0d1117;"
    )

    st.markdown(
        f"""
        <!-- Google Fonts: Montserrat -->
        <link rel="preconnect" href="https://fonts.googleapis.com">
        <link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
        <link href="https://fonts.googleapis.com/css2?family=Montserrat:wght@400;600;700;900&display=swap" rel="stylesheet">

        <style>
        /* ── Background & base font ──────────────────────────────── */
        .stApp {{
            {bg_css}
            background-size: cover;
            background-attachment: fixed;
            background-position: center;
            font-family: 'Montserrat', sans-serif;
            color: #f0f0f0;
        }}

        /* ── Header ──────────────────────────────────────────────── */
        .farmbot-title {{
            font-family: 'Montserrat', sans-serif;
            font-size:  clamp(2.4rem, 6vw, 4.2rem);
            font-weight: 900;
            letter-spacing: 0.18em;
            text-align: center;
            background: linear-gradient(135deg, #76d275 0%, #a5f3a4 50%, #29a329 100%);
            -webkit-background-clip: text;
            -webkit-text-fill-color: transparent;
            background-clip: text;
            margin-bottom: 0.1rem;
            animation: fadeInDown 0.8s ease;
        }}

        .farmbot-tagline {{
            text-align: center;
            font-size: 0.88rem;
            letter-spacing: 0.25em;
            color: #aed6ae;
            text-transform: uppercase;
            margin-bottom: 1.4rem;
            animation: fadeInDown 1s ease;
        }}

        /* ── Panel cards ─────────────────────────────────────────── */
        .panel-card {{
            background: rgba(10, 20, 10, 0.72);
            border: 1px solid rgba(118, 210, 117, 0.25);
            border-radius: 14px;
            padding: 1.1rem 1rem;
            margin-bottom: 0.8rem;
            box-shadow: 0 4px 24px rgba(0,0,0,0.45);
            animation: fadeIn 0.6s ease;
        }}

        .panel-title {{
            font-size: 0.78rem;
            font-weight: 700;
            letter-spacing: 0.2em;
            text-transform: uppercase;
            color: #76d275;
            margin-bottom: 0.6rem;
            border-bottom: 1px solid rgba(118,210,117,0.2);
            padding-bottom: 0.3rem;
        }}

        /* ── Detection items ─────────────────────────────────────── */
        .det-item {{
            background: rgba(118,210,117,0.08);
            border-left: 3px solid #76d275;
            border-radius: 6px;
            padding: 0.45rem 0.6rem;
            margin: 0.35rem 0;
            transition: background 0.2s ease;
        }}
        .det-item:hover {{
            background: rgba(118,210,117,0.18);
        }}
        .det-plant {{
            font-weight: 700;
            font-size: 0.88rem;
            color: #cef5cd;
        }}
        .det-disease {{
            font-size: 0.78rem;
            color: #94d893;
        }}
        .det-conf {{
            font-size: 0.72rem;
            color: #aaa;
            float: right;
            font-weight: 600;
        }}

        /* ── NPK fields ──────────────────────────────────────────── */
        .npk-row {{
            display: flex;
            justify-content: space-between;
            align-items: center;
            padding: 0.38rem 0;
            border-bottom: 1px solid rgba(255,255,255,0.06);
            font-size: 0.84rem;
        }}
        .npk-label {{ color: #94d893; font-weight: 600; }}
        .npk-value {{ color: #ccc; font-style: italic; }}

        /* ── Device badge ────────────────────────────────────────── */
        .device-badge {{
            display: inline-block;
            background: rgba(118,210,117,0.15);
            border: 1px solid rgba(118,210,117,0.4);
            border-radius: 20px;
            padding: 0.15rem 0.65rem;
            font-size: 0.7rem;
            letter-spacing: 0.1em;
            color: #76d275;
            text-transform: uppercase;
        }}

        /* ── Animations ──────────────────────────────────────────── */
        @keyframes fadeIn {{
            from {{ opacity: 0; transform: translateY(6px); }}
            to   {{ opacity: 1; transform: translateY(0); }}
        }}
        @keyframes fadeInDown {{
            from {{ opacity: 0; transform: translateY(-12px); }}
            to   {{ opacity: 1; transform: translateY(0); }}
        }}

        /* ── Center image display ────────────────────────────────── */
        .stImage > img {{
            border-radius: 12px;
            border: 1px solid rgba(118,210,117,0.22);
            box-shadow: 0 6px 28px rgba(0,0,0,0.5);
            width: 100%;
        }}

        /* ── Misc Streamlit overrides ────────────────────────────── */
        .stRadio > label {{
            font-size: 0.83rem;
            color: #aed6ae;
        }}
        .stTabs [data-baseweb="tab"] {{
            color: #aed6ae;
        }}
        div[data-testid="stFileUploader"] {{
            border: 1.5px dashed rgba(118,210,117,0.4) !important;
            border-radius: 10px;
            padding: 0.4rem;
        }}

        /* Hide Streamlit default header/footer */
        header[data-testid="stHeader"] {{ display: none !important; }}
        footer {{ display: none !important; }}
        </style>
        """,
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
# Sub-components
# ─────────────────────────────────────────────────────────────────────────────
def render_header() -> None:
    st.markdown('<h1 class="farmbot-title">🌿 FARMBOT</h1>', unsafe_allow_html=True)
    st.markdown(
        '<p class="farmbot-tagline">AI-Powered Plant & Disease Detection</p>',
        unsafe_allow_html=True,
    )


def render_left_panel(detections: list[dict]) -> None:
    """Render detection results in the left column."""
    device_label = "Apple MPS" if DEVICE == "mps" else "CPU"
    st.markdown(
        f"""
        <div class="panel-card">
            <div class="panel-title">Detection Results</div>
            <span class="device-badge">⚡ {device_label}</span>
        </div>
        """,
        unsafe_allow_html=True,
    )

    if detections is None:
        # Placeholder before any image is submitted
        st.markdown(
            '<div class="panel-card" style="color:#666;font-size:0.82rem;">'
            'Upload a photo or use camera to detect plants & diseases.'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    if len(detections) == 0:
        st.markdown(
            '<div class="panel-card" style="color:#e07b54;font-size:0.88rem;">'
            '⚠️ No detections found.<br>'
            '<span style="font-size:0.78rem;color:#888;">Try a clearer or closer image.</span>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    # Render each detection
    items_html = ""
    for det in detections:
        plant, condition = parse_detection_label(det["label"])
        conf_pct = f"{det['conf'] * 100:.1f}%"
        items_html += (
            f'<div class="det-item">'
            f'  <span class="det-conf">{conf_pct}</span>'
            f'  <div class="det-plant">{plant}</div>'
            f'  <div class="det-disease">{condition}</div>'
            f'</div>'
        )

    st.markdown(
        f'<div class="panel-card">{items_html}</div>',
        unsafe_allow_html=True,
    )

    # Summary count
    st.markdown(
        f'<div style="font-size:0.72rem;color:#666;text-align:right;margin-top:-0.4rem;">'
        f'{len(detections)} detection(s)</div>',
        unsafe_allow_html=True,
    )


def render_right_panel() -> None:
    """Render static NPK + soil info panel on the right."""
    npk_rows = [
        ("Nitrogen (N)",   "NA"),
        ("Phosphorus (P)", "NA"),
        ("Potassium (K)",  "NA"),
        ("Soil pH",        "NA"),
        ("Moisture",       "NA"),
        ("Temperature",    "NA"),
    ]
    rows_html = "".join(
        f'<div class="npk-row">'
        f'  <span class="npk-label">{label}</span>'
        f'  <span class="npk-value">{value}</span>'
        f'</div>'
        for label, value in npk_rows
    )
    st.markdown(
        f'<div class="panel-card">'
        f'  <div class="panel-title">Soil & Nutrient Levels</div>'
        f'  {rows_html}'
        f'</div>',
        unsafe_allow_html=True,
    )

    # Recommendations placeholder
    st.markdown(
        '<div class="panel-card">'
        '  <div class="panel-title">Recommendations</div>'
        '  <div style="font-size:0.8rem;color:#666;font-style:italic;">'
        '    Connect soil sensors to enable real-time NPK analysis and'
        '    AI-generated treatment recommendations.'
        '  </div>'
        '</div>',
        unsafe_allow_html=True,
    )


def render_center_panel(
    pil_image: Image.Image | None,
    annotated_bgr: np.ndarray | None,
    detections: list[dict] | None,
) -> None:
    """Render the main image/annotation area in the centre column."""
    if pil_image is None:
        # Welcome placeholder
        st.markdown(
            '<div class="panel-card" style="text-align:center;padding:3rem 1rem;">'
            '  <div style="font-size:2.5rem;">🌱</div>'
            '  <div style="font-size:1rem;font-weight:700;color:#76d275;margin:.5rem 0;">Ready to Analyse</div>'
            '  <div style="font-size:0.82rem;color:#666;">'
            '    Upload a plant photo or use your camera<br>to begin AI detection.'
            '  </div>'
            '</div>',
            unsafe_allow_html=True,
        )
        return

    if annotated_bgr is not None and (detections is not None):
        # Convert BGR → RGB for display
        annotated_rgb = annotated_bgr[:, :, ::-1]
        st.image(annotated_rgb, caption="Annotated Result", use_container_width=True)
    else:
        # Show original while running (should not happen but fallback)
        st.image(pil_image, caption="Input Image", use_container_width=True)


# ─────────────────────────────────────────────────────────────────────────────
# Session state initialisation
# ─────────────────────────────────────────────────────────────────────────────
def init_session_state() -> None:
    defaults = {
        "pil_image":     None,   # PIL Image of current input
        "annotated_bgr": None,   # numpy BGR annotated image
        "detections":    None,   # list of dicts or None
        "last_source":   None,   # "upload" | "camera"
    }
    for key, val in defaults.items():
        if key not in st.session_state:
            st.session_state[key] = val


# ─────────────────────────────────────────────────────────────────────────────
# Main application
# ─────────────────────────────────────────────────────────────────────────────
def main() -> None:
    inject_css()
    init_session_state()
    render_header()

    # ── Input mode selector ────────────────────────────────────────────────
    col_spacer1, col_mode, col_spacer2 = st.columns([2, 1.6, 2])
    with col_mode:
        input_mode = st.radio(
            "Input source",
            options=["📁 Upload Photo", "📷 Live Camera"],
            horizontal=True,
            label_visibility="collapsed",
        )

    st.markdown("<br>", unsafe_allow_html=True)

    # ── Three-column layout ────────────────────────────────────────────────
    col_left, col_centre, col_right = st.columns([1, 2.2, 1], gap="medium")

    # ── Input widgets ──────────────────────────────────────────────────────
    uploaded_file = None
    camera_image  = None

    if input_mode == "📁 Upload Photo":
        with col_centre:
            uploaded_file = st.file_uploader(
                "Drop a plant image here",
                type=["jpg", "jpeg", "png", "webp"],
                accept_multiple_files=False,
                label_visibility="collapsed",
                key="file_uploader",
            )
    else:
        with col_centre:
            camera_image = st.camera_input(
                "Point camera at a plant",
                label_visibility="collapsed",
                key="camera_input",
            )

    # ── Determine new input & run inference ───────────────────────────────
    new_source = None

    if uploaded_file is not None:
        new_source = "upload"
        source_file = uploaded_file
    elif camera_image is not None:
        new_source = "camera"
        source_file = camera_image
    else:
        source_file = None

    if new_source is not None:
        # Run inference with spinner in the centre column
        with col_centre:
            with st.spinner("🔍 Analysing plant…"):
                try:
                    pil_image = pil_from_upload(source_file)
                    annotated_bgr, detections = run_inference(pil_image)

                    # Store in session state
                    st.session_state["pil_image"]     = pil_image
                    st.session_state["annotated_bgr"] = annotated_bgr
                    st.session_state["detections"]    = detections
                    st.session_state["last_source"]   = new_source

                except Exception:
                    st.error("An error occurred during inference. Please try another image.")
                    st.code(traceback.format_exc())

    # ── Render panels using session state ─────────────────────────────────
    with col_left:
        render_left_panel(st.session_state["detections"])

    with col_centre:
        render_center_panel(
            st.session_state["pil_image"],
            st.session_state["annotated_bgr"],
            st.session_state["detections"],
        )

    with col_right:
        render_right_panel()

    # ── Footer ─────────────────────────────────────────────────────────────
    st.markdown(
        '<div style="text-align:center;margin-top:2rem;font-size:0.7rem;'
        'color:rgba(255,255,255,0.18);letter-spacing:0.12em;">'
        'FARMBOT · Powered by YOLOv8n-OBB · MIT · 2026'
        '</div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────────────────────────────────────
if __name__ == "__main__":
    main()
