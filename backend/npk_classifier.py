"""
Rule-based soil classifier for NPK and other sensor readings.

Each value is compared against configurable thresholds and classified
as Low, Normal, or High.

Ranges are based on general agricultural guidelines:
  Nitrogen  : Low < 25 ppm  | Normal 25–50 ppm  | High > 50 ppm
  Phosphorus: Low < 15 ppm  | Normal 15–30 ppm  | High > 30 ppm
  Potassium : Low < 100 ppm | Normal 100–200 ppm | High > 200 ppm
  EC        : Low < 0.8 dS/m| Normal 0.8–2.5 dS/m| High > 2.5 dS/m
  Moisture  : Low < 20 %    | Normal 20–60 %    | High > 60 %
  Temperature: Low < 10 °C  | Normal 10–30 °C   | High > 30 °C
  pH        : Low < 6.0     | Normal 6.0–7.5    | High > 7.5

These thresholds can be adjusted here without touching any other code.
"""

from __future__ import annotations

from typing import Optional
from schemas import NpkInput, NpkSummary, NutrientStatus

# ── Configurable thresholds ───────────────────────────────────────────────────
# key: (low_upper_bound, high_lower_bound)
# "Normal" is the inclusive range between the two bounds.

NPK_THRESHOLDS: dict[str, tuple[float, float]] = {
    "nitrogen":               (25.0,  50.0),
    "phosphorus":             (15.0,  30.0),
    "potassium":              (100.0, 200.0),
    "electrical_conductivity":(0.8,   2.5),
    "moisture":               (20.0,  60.0),
    "temperature":            (10.0,  30.0),
    "ph":                     (6.0,   7.5),
}

# Friendly notes per level
_NOTES: dict[str, dict[str, str]] = {
    "nitrogen": {
        "Low":    "Nitrogen is low — consider adding compost or nitrogen-rich fertiliser.",
        "Normal": "Nitrogen is within the healthy range.",
        "High":   "Nitrogen is elevated — reduce nitrogenous fertiliser to avoid burn.",
    },
    "phosphorus": {
        "Low":    "Phosphorus is low — consider bone meal or rock phosphate.",
        "Normal": "Phosphorus is within the healthy range.",
        "High":   "Phosphorus is high — excess can lock out other nutrients.",
    },
    "potassium": {
        "Low":    "Potassium is low — consider potash or wood ash.",
        "Normal": "Potassium is within the healthy range.",
        "High":   "Potassium is high — may compete with calcium and magnesium uptake.",
    },
    "electrical_conductivity": {
        "Low":    "EC is low — soil may lack dissolved minerals; consider balanced fertilisation.",
        "Normal": "EC is within a healthy range for most crops.",
        "High":   "EC is high — risk of salt stress; flush soil with water and reduce fertiliser.",
    },
    "moisture": {
        "Low":    "Soil is dry — increase irrigation frequency or adjust watering schedule.",
        "Normal": "Soil moisture is within the optimal range.",
        "High":   "Soil is saturated — reduce irrigation and ensure good drainage.",
    },
    "temperature": {
        "Low":    "Soil temperature is cool — consider mulching to warm the bed.",
        "Normal": "Soil temperature is in a good range for most crops.",
        "High":   "Soil temperature is high — mulch to retain moisture and cool the root zone.",
    },
    "ph": {
        "Low":    "Soil is acidic — consider adding agricultural lime to raise pH.",
        "Normal": "Soil pH is optimal for most crops.",
        "High":   "Soil is alkaline — consider sulphur or acidifying fertilisers to lower pH.",
    },
}


def classify_nutrient(
    value: Optional[float],
    nutrient: str,
) -> NutrientStatus:
    """
    Classify a single nutrient value.

    Parameters
    ----------
    value   : float or None.  If None, returns 'Not provided'.
    nutrient: one of 'nitrogen', 'phosphorus', 'potassium'.

    Returns
    -------
    NutrientStatus with level and an explanatory note.
    """
    if value is None:
        return NutrientStatus(value=None, level="Not provided", note="No value entered.")

    low_bound, high_bound = NPK_THRESHOLDS[nutrient]

    if value < low_bound:
        level = "Low"
    elif value > high_bound:
        level = "High"
    else:
        level = "Normal"

    return NutrientStatus(value=value, level=level, note=_NOTES[nutrient][level])


def classify_npk(npk: Optional[NpkInput]) -> NpkSummary:
    """
    Classify all soil sensor values and build a summary.
    Handles completely missing input gracefully.
    """
    if npk is None:
        npk = NpkInput()

    n_status  = classify_nutrient(npk.nitrogen,               "nitrogen")
    p_status  = classify_nutrient(npk.phosphorus,             "phosphorus")
    k_status  = classify_nutrient(npk.potassium,              "potassium")
    ec_status = classify_nutrient(npk.electrical_conductivity, "electrical_conductivity")
    mo_status = classify_nutrient(npk.moisture,               "moisture")
    te_status = classify_nutrient(npk.temperature,            "temperature")
    ph_status = classify_nutrient(npk.ph,                     "ph")

    all_statuses = [n_status, p_status, k_status, ec_status, mo_status, te_status, ph_status]
    provided = [s for s in all_statuses if s.level != "Not provided"]

    if not provided:
        overall = "No soil values provided."
    else:
        issues = [s for s in provided if s.level != "Normal"]
        if not issues:
            overall = "All provided readings are within healthy ranges."
        else:
            overall = f"{len(issues)} reading(s) out of optimal range."

    return NpkSummary(
        nitrogen=n_status,
        phosphorus=p_status,
        potassium=k_status,
        electrical_conductivity=ec_status,
        moisture=mo_status,
        temperature=te_status,
        ph=ph_status,
        overall_note=overall,
    )
