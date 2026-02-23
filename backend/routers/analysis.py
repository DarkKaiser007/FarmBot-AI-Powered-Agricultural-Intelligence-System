"""
AI Analysis router – POST /api/analyze

Combines optional NPK soil data and optional image detection results,
runs local rule-based NPK classification, then calls Gemini to produce:
  - soil health analysis
  - plant health analysis
  - practical improvement recommendations

The Gemini API key is server-side only and never exposed to the client.
"""

from __future__ import annotations

import logging
import os
import textwrap
from typing import Optional

import google.generativeai as genai
from fastapi import APIRouter, HTTPException

from npk_classifier import classify_npk
from schemas import (
    AnalysisRequest,
    AnalysisResponse,
    DetectionSummary,
    NpkSummary,
)

logger = logging.getLogger("farmbot.analysis")

router = APIRouter(prefix="/api", tags=["analysis"])

# ── Gemini configuration ─────────────────────────────────────────────────────
_GEMINI_API_KEY: str | None = os.getenv("GEMINI_API_KEY")
_GEMINI_MODEL: str = os.getenv("GEMINI_MODEL", "gemini-2.0-flash")

try:
    if not _GEMINI_API_KEY:
        raise ValueError("GEMINI_API_KEY not set in environment / .env")
    genai.configure(api_key=_GEMINI_API_KEY)
    _gemini = genai.GenerativeModel(_GEMINI_MODEL)
    logger.info("Gemini model '%s' configured.", _GEMINI_MODEL)
except Exception as exc:  # pragma: no cover
    _gemini = None  # type: ignore[assignment]
    logger.error("Failed to configure Gemini: %s", exc)


# ── Prompt builder ───────────────────────────────────────────────────────────

def _build_prompt(
    npk_summary: Optional[NpkSummary],
    detections: Optional[list[DetectionSummary]],
) -> str:
    """
    Build the Gemini prompt from whatever data is available.
    """
    sections: list[str] = []

    # Soil section
    if npk_summary and any(
        s.level != "Not provided"
        for s in [
            npk_summary.nitrogen, npk_summary.phosphorus, npk_summary.potassium,
            npk_summary.electrical_conductivity, npk_summary.moisture,
            npk_summary.temperature, npk_summary.ph,
        ]
    ):
        def _fmt(name: str, s, unit: str = "ppm"):
            if s.level == "Not provided":
                return None
            return f"  {name}: {s.value:.2f} {unit} → {s.level}. {s.note}"

        rows = [
            _fmt("Nitrogen (N)",               npk_summary.nitrogen,                "ppm"),
            _fmt("Phosphorus (P)",              npk_summary.phosphorus,              "ppm"),
            _fmt("Potassium (K)",               npk_summary.potassium,               "ppm"),
            _fmt("Electrical Conductivity (EC)",npk_summary.electrical_conductivity, "dS/m"),
            _fmt("Moisture",                    npk_summary.moisture,                "%"),
            _fmt("Temperature",                 npk_summary.temperature,             "°C"),
            _fmt("pH",                          npk_summary.ph,                      ""),
        ]
        body = "\n".join(r for r in rows if r)

        sections.append(textwrap.dedent(f"""
            ## Soil Sensor Data
            {body}
            Overall: {npk_summary.overall_note}
        """).strip())

    # Image detection section
    if detections:
        det_lines = "\n".join(
            f"  - {d.plant}: {d.condition} (confidence {d.confidence * 100:.1f}%)"
            for d in detections[:5]  # top 5 only
        )
        sections.append(textwrap.dedent(f"""
            ## Plant Image Analysis
            {det_lines}
        """).strip())

    if not sections:
        return ""

    combined = "\n\n".join(sections)

    prompt = textwrap.dedent(f"""
        You are an expert agricultural scientist and plant pathologist.
        Analyse the following FarmBot sensor and/or image data and provide
        concise, actionable advice.

        {combined}

        Please respond in the following structured format (use these exact headings):

        ### Soil Health Analysis
        (Analyse the NPK levels if provided. If not, say so briefly.)

        ### Plant Health Analysis
        (Analyse the detected plant conditions if provided. If not, say so briefly.)

        ### Recommendations
        (Give 3–5 practical, prioritised next steps the farmer should take.
        Base them on whichever data is available.
        If no data was provided for a section, focus on the data that was.)

        Be concise (aim for 2–4 sentences per section). Use plain language.
        Do NOT repeat the input data verbatim.
    """).strip()

    return prompt


# ── Rule-based fallback ───────────────────────────────────────────────────────

_FIELD_LABELS: dict[str, str] = {
    "nitrogen":               "Nitrogen (N)",
    "phosphorus":             "Phosphorus (P)",
    "potassium":              "Potassium (K)",
    "electrical_conductivity":"Electrical Conductivity (EC)",
    "moisture":               "Moisture",
    "temperature":            "Temperature",
    "ph":                     "pH",
}

def _rule_based_response(
    npk_summary: Optional[NpkSummary],
    detections: Optional[list[DetectionSummary]],
) -> tuple[str, str, str]:
    """Generate plain-English analysis without Gemini."""

    # ── Soil health ──────────────────────────────────────────────
    soil_lines: list[str] = []
    if npk_summary:
        fields = [
            ("nitrogen", npk_summary.nitrogen),
            ("phosphorus", npk_summary.phosphorus),
            ("potassium", npk_summary.potassium),
            ("electrical_conductivity", npk_summary.electrical_conductivity),
            ("moisture", npk_summary.moisture),
            ("temperature", npk_summary.temperature),
            ("ph", npk_summary.ph),
        ]
        provided = [(k, s) for k, s in fields if s.level != "Not provided"]
        if not provided:
            soil_lines.append("No soil values were entered.")
        else:
            for key, status in provided:
                label = _FIELD_LABELS[key]
                val_str = f"{status.value}" if status.value is not None else "—"
                soil_lines.append(
                    f"• {label}: {val_str} → {status.level}. {status.note}"
                )
        overall = npk_summary.overall_note
        if overall:
            soil_lines.append(f"\nOverall: {overall}")
    else:
        soil_lines.append("No soil data provided.")

    soil_health = "\n".join(soil_lines)

    # ── Plant health ─────────────────────────────────────────────
    if detections:
        plant_lines = [
            f"• {d.plant}: {d.condition} (confidence {d.confidence * 100:.0f}%)"
            for d in detections[:5]
        ]
        plant_health = "\n".join(plant_lines)
    else:
        plant_health = "No plant image data provided."

    # ── Recommendations ──────────────────────────────────────────
    recs: list[str] = []
    if npk_summary:
        fields = [
            ("nitrogen", npk_summary.nitrogen),
            ("phosphorus", npk_summary.phosphorus),
            ("potassium", npk_summary.potassium),
            ("electrical_conductivity", npk_summary.electrical_conductivity),
            ("moisture", npk_summary.moisture),
            ("temperature", npk_summary.temperature),
            ("ph", npk_summary.ph),
        ]
        for key, status in fields:
            if status.level in ("Low", "High"):
                recs.append(f"• {_FIELD_LABELS[key]}: {status.note}")
    if detections:
        for d in detections[:3]:
            if d.condition.lower() not in ("healthy", "normal", "good"):
                recs.append(
                    f"• Detected {d.condition} on {d.plant} — inspect the plant closely and consider targeted treatment."
                )
    if not recs:
        recs.append("• All provided readings appear within healthy ranges. Continue regular monitoring.")

    recommendations = "\n".join(recs)
    return soil_health, plant_health, recommendations


# ── Response parser ───────────────────────────────────────────────────────────

def _parse_gemini_response(text: str) -> tuple[str, str, str]:
    """
    Extract the three sections from the Gemini markdown response.
    Returns (soil_health, plant_health, recommendations).
    Falls back gracefully if headers are missing.
    """
    import re

    def _extract(header: str) -> str:
        pattern = rf"###\s*{re.escape(header)}\s*\n(.*?)(?=###|\Z)"
        m = re.search(pattern, text, re.DOTALL | re.IGNORECASE)
        if m:
            return m.group(1).strip()
        return text.strip()

    soil    = _extract("Soil Health Analysis")
    plant   = _extract("Plant Health Analysis")
    recs    = _extract("Recommendations")

    return soil, plant, recs


# ── Endpoint ─────────────────────────────────────────────────────────────────

@router.post("/analyze", response_model=AnalysisResponse)
async def analyze(payload: AnalysisRequest) -> AnalysisResponse:
    """
    Run combined AI analysis using optional NPK values and/or image detections.

    All input fields are optional; at least one must be present.
    """
    # Guard: nothing provided
    has_npk = payload.npk is not None and any(
        v is not None
        for v in [
            payload.npk.nitrogen, payload.npk.phosphorus, payload.npk.potassium,
            payload.npk.electrical_conductivity, payload.npk.moisture,
            payload.npk.temperature, payload.npk.ph,
        ]
    )
    has_detections = bool(payload.detections)

    if not has_npk and not has_detections:
        raise HTTPException(
            status_code=422,
            detail=(
                "No data provided. Please enter at least one NPK value "
                "or capture an image first."
            ),
        )

    # NPK classification (always run, handles None gracefully)
    npk_summary = classify_npk(payload.npk) if payload.npk is not None else None

    # Build prompt
    prompt = _build_prompt(npk_summary, payload.detections)

    # Gemini call (with rule-based fallback on any error)
    is_fallback = False
    if _gemini is None:
        logger.warning("Gemini not configured — using rule-based fallback.")
        soil_health, plant_health, recommendations = _rule_based_response(
            npk_summary, payload.detections
        )
        is_fallback = True
    else:
        try:
            response = _gemini.generate_content(prompt)
            raw_text: str = response.text
            soil_health, plant_health, recommendations = _parse_gemini_response(raw_text)
        except Exception as exc:
            logger.warning("Gemini API error (%s) — using rule-based fallback.", exc)
            soil_health, plant_health, recommendations = _rule_based_response(
                npk_summary, payload.detections
            )
            is_fallback = True

    # Track which data sources were used
    sources: list[str] = []
    if has_npk:
        sources.append("npk")
    if has_detections:
        sources.append("image")

    return AnalysisResponse(
        soil_health=soil_health,
        plant_health=plant_health,
        recommendations=recommendations,
        npk_summary=npk_summary,
        sources_used=sources,
        is_fallback=is_fallback,
    )
