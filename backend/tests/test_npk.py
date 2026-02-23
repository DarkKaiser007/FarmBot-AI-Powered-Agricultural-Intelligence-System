"""
Tests for the NPK classifier and the /api/analyze endpoint.

Run from the repo root:
  ./.venv/bin/pytest backend/tests/test_npk.py -v
"""

from __future__ import annotations

import sys
import os
from typing import Any
from unittest.mock import MagicMock, patch

import pytest

# ── Make backend package importable ──────────────────────────────────────────
BACKEND_DIR = os.path.join(os.path.dirname(__file__), "..")
sys.path.insert(0, os.path.abspath(BACKEND_DIR))

from schemas import NpkInput  # noqa: E402
from npk_classifier import classify_nutrient, classify_npk, NPK_THRESHOLDS  # noqa: E402


# ══════════════════════════════════════════════════════════════════════════════
#  NPK CLASSIFIER UNIT TESTS
# ══════════════════════════════════════════════════════════════════════════════


class TestClassifyNutrient:
    """classify_nutrient(value, nutrient) → NutrientStatus"""

    # ── Nitrogen ──────────────────────────────────────────────────────────────
    def test_nitrogen_low(self):
        status = classify_nutrient(10.0, "nitrogen")
        assert status.level == "Low"
        assert status.value == 10.0

    def test_nitrogen_normal_lower_boundary(self):
        status = classify_nutrient(25.0, "nitrogen")
        assert status.level == "Normal"

    def test_nitrogen_normal(self):
        status = classify_nutrient(37.5, "nitrogen")
        assert status.level == "Normal"

    def test_nitrogen_normal_upper_boundary(self):
        status = classify_nutrient(50.0, "nitrogen")
        assert status.level == "Normal"

    def test_nitrogen_high(self):
        status = classify_nutrient(75.0, "nitrogen")
        assert status.level == "High"
        assert status.value == 75.0

    # ── Phosphorus ────────────────────────────────────────────────────────────
    def test_phosphorus_low(self):
        assert classify_nutrient(5.0, "phosphorus").level == "Low"

    def test_phosphorus_normal_lower_boundary(self):
        assert classify_nutrient(15.0, "phosphorus").level == "Normal"

    def test_phosphorus_normal(self):
        assert classify_nutrient(22.0, "phosphorus").level == "Normal"

    def test_phosphorus_normal_upper_boundary(self):
        assert classify_nutrient(30.0, "phosphorus").level == "Normal"

    def test_phosphorus_high(self):
        assert classify_nutrient(45.0, "phosphorus").level == "High"

    # ── Potassium ─────────────────────────────────────────────────────────────
    def test_potassium_low(self):
        assert classify_nutrient(50.0, "potassium").level == "Low"

    def test_potassium_normal_lower_boundary(self):
        assert classify_nutrient(100.0, "potassium").level == "Normal"

    def test_potassium_normal(self):
        assert classify_nutrient(150.0, "potassium").level == "Normal"

    def test_potassium_normal_upper_boundary(self):
        assert classify_nutrient(200.0, "potassium").level == "Normal"

    def test_potassium_high(self):
        assert classify_nutrient(350.0, "potassium").level == "High"

    # ── Electrical Conductivity ───────────────────────────────────────────────
    def test_ec_low(self):
        assert classify_nutrient(0.3, "electrical_conductivity").level == "Low"

    def test_ec_normal(self):
        assert classify_nutrient(1.5, "electrical_conductivity").level == "Normal"

    def test_ec_high(self):
        assert classify_nutrient(3.0, "electrical_conductivity").level == "High"

    # ── Moisture ──────────────────────────────────────────────────────────────
    def test_moisture_low(self):
        assert classify_nutrient(10.0, "moisture").level == "Low"

    def test_moisture_normal(self):
        assert classify_nutrient(40.0, "moisture").level == "Normal"

    def test_moisture_high(self):
        assert classify_nutrient(80.0, "moisture").level == "High"

    # ── Temperature ───────────────────────────────────────────────────────────
    def test_temperature_low(self):
        assert classify_nutrient(5.0, "temperature").level == "Low"

    def test_temperature_normal(self):
        assert classify_nutrient(22.0, "temperature").level == "Normal"

    def test_temperature_high(self):
        assert classify_nutrient(35.0, "temperature").level == "High"

    # ── pH ────────────────────────────────────────────────────────────────────
    def test_ph_low(self):
        assert classify_nutrient(5.0, "ph").level == "Low"

    def test_ph_normal(self):
        assert classify_nutrient(6.8, "ph").level == "Normal"

    def test_ph_high(self):
        assert classify_nutrient(8.0, "ph").level == "High"

    # ── None (not provided) ───────────────────────────────────────────────────
    def test_nitrogen_none(self):
        status = classify_nutrient(None, "nitrogen")
        assert status.level == "Not provided"
        assert status.value is None

    def test_new_fields_none(self):
        for nutrient in ("electrical_conductivity", "moisture", "temperature", "ph"):
            assert classify_nutrient(None, nutrient).level == "Not provided"

    # ── Note strings are present ──────────────────────────────────────────────
    def test_note_is_non_empty(self):
        all_nutrients = ("nitrogen", "phosphorus", "potassium",
                         "electrical_conductivity", "moisture", "temperature", "ph")
        for nutrient in all_nutrients:
            thresholds = NPK_THRESHOLDS[nutrient]
            for value in (thresholds[0] - 1, (thresholds[0] + thresholds[1]) / 2, thresholds[1] + 1):
                status = classify_nutrient(max(0, value), nutrient)
                assert isinstance(status.note, str) and len(status.note) > 0


class TestClassifyNpk:
    """classify_npk(NpkInput) → NpkSummary"""

    def test_all_npk_low(self):
        npk = NpkInput(nitrogen=10.0, phosphorus=5.0, potassium=50.0)
        summary = classify_npk(npk)
        assert summary.nitrogen.level == "Low"
        assert summary.phosphorus.level == "Low"
        assert summary.potassium.level == "Low"

    def test_all_npk_normal(self):
        npk = NpkInput(nitrogen=30.0, phosphorus=20.0, potassium=150.0)
        summary = classify_npk(npk)
        assert summary.nitrogen.level == "Normal"
        assert summary.phosphorus.level == "Normal"
        assert summary.potassium.level == "Normal"

    def test_new_fields(self):
        npk = NpkInput(electrical_conductivity=1.5, moisture=40.0, temperature=22.0, ph=6.8)
        summary = classify_npk(npk)
        assert summary.electrical_conductivity.level == "Normal"
        assert summary.moisture.level == "Normal"
        assert summary.temperature.level == "Normal"
        assert summary.ph.level == "Normal"

    def test_partial_one_value(self):
        npk = NpkInput(nitrogen=40.0)
        summary = classify_npk(npk)
        assert summary.nitrogen.level == "Normal"
        assert summary.phosphorus.level == "Not provided"
        assert summary.electrical_conductivity.level == "Not provided"
        assert summary.ph.level == "Not provided"

    def test_all_none(self):
        npk = NpkInput()
        summary = classify_npk(npk)
        for field in ("nitrogen", "phosphorus", "potassium",
                      "electrical_conductivity", "moisture", "temperature", "ph"):
            assert getattr(summary, field).level == "Not provided"

    def test_overall_note_is_string(self):
        npk = NpkInput(nitrogen=30.0, ph=6.8)
        summary = classify_npk(npk)
        assert isinstance(summary.overall_note, str)


# ══════════════════════════════════════════════════════════════════════════════
#  /api/analyze ENDPOINT TESTS  (FastAPI TestClient + mocked Gemini)
# ══════════════════════════════════════════════════════════════════════════════


def _make_gemini_mock(text: str) -> MagicMock:
    """Return a mock GenerativeModel whose generate_content returns *text*."""
    mock_response = MagicMock()
    mock_response.text = text
    mock_model = MagicMock()
    mock_model.generate_content.return_value = mock_response
    return mock_model


_FAKE_GEMINI_RESPONSE = """
SOIL_HEALTH: Soil nutrient levels are adequate for general crop production.
PLANT_HEALTH: Plants appear healthy with no significant stress indicators.
RECOMMENDATIONS: Maintain current irrigation schedule. Monitor nitrogen weekly.
"""


@pytest.fixture
def client():
    """FastAPI TestClient with Gemini mocked out."""
    from fastapi.testclient import TestClient

    fake_model = _make_gemini_mock(_FAKE_GEMINI_RESPONSE)

    # Patch the module-level _gemini inside analysis.py
    with patch("routers.analysis._gemini", fake_model):
        from main import app
        yield TestClient(app)


class TestAnalyzeEndpoint:
    """POST /api/analyze integration tests."""

    def test_npk_only_request(self, client: Any):
        payload = {
            "npk": {"nitrogen": 30.0, "phosphorus": 20.0, "potassium": 150.0},
        }
        r = client.post("/api/analyze", json=payload)
        assert r.status_code == 200
        body = r.json()
        assert "soil_health" in body
        assert "plant_health" in body
        assert "recommendations" in body
        assert "npk_summary" in body
        assert "npk" in body["sources_used"]

    def test_detections_only_request(self, client: Any):
        payload = {
            "detections": [
                {"plant": "Tomato", "condition": "Healthy", "confidence": 0.92}
            ]
        }
        r = client.post("/api/analyze", json=payload)
        assert r.status_code == 200
        body = r.json()
        assert "image" in body["sources_used"]

    def test_combined_request(self, client: Any):
        payload = {
            "npk": {"nitrogen": 10.0},
            "detections": [
                {"plant": "Corn", "condition": "Leaf Blight", "confidence": 0.85}
            ],
        }
        r = client.post("/api/analyze", json=payload)
        assert r.status_code == 200
        body = r.json()
        sources = body["sources_used"]
        assert "npk" in sources
        assert "image" in sources

    def test_empty_request_returns_422(self, client: Any):
        """Both npk and detections absent → 422 Unprocessable Entity."""
        r = client.post("/api/analyze", json={})
        assert r.status_code == 422

    def test_negative_npk_value_rejected(self, client: Any):
        """Negative NPK values should fail schema validation → 422."""
        payload = {"npk": {"nitrogen": -5.0}}
        r = client.post("/api/analyze", json=payload)
        assert r.status_code == 422

    def test_gemini_error_falls_back_gracefully(self, client: Any):
        """If Gemini raises, should return 200 with is_fallback=True (rule-based)."""
        from routers import analysis as analysis_mod

        broken_model = MagicMock()
        broken_model.generate_content.side_effect = RuntimeError("API down")

        with patch.object(analysis_mod, "_gemini", broken_model):
            payload = {"npk": {"nitrogen": 30.0}}
            r = client.post("/api/analyze", json=payload)
            assert r.status_code == 200
            body = r.json()
            assert body["is_fallback"] is True
            assert "soil_health" in body
            assert "recommendations" in body
