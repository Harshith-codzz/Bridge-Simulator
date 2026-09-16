"""
Integration and unit tests for the FastAPI bridge recommendation API.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)


def test_health_endpoint():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    data = response.json()
    assert "version" in data
    assert "db_connected" in data
    assert "ml_models_loaded" in data


def test_validate_endpoint_valid():
    payload = {
        "bridge_type": "Beam Bridge",
        "span_length": 30.0,
        "width": 10.0,
        "height": 5.0,
        "soil_type": "Gravel",
    }
    response = client.post("/api/v1/bridge/validate", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert data["is_valid"] is True
    assert len(data["errors"]) == 0


def test_validate_endpoint_invalid_span():
    payload = {
        "bridge_type": "Beam Bridge",
        "span_length": 150.0,  # exceeds max span of 80m for Beam Bridge
        "width": 10.0,
        "height": 5.0,
        "soil_type": "Gravel",
    }
    # This should fail schema validator (model_validator) returning 422
    response = client.post("/api/v1/bridge/validate", json=payload)
    assert response.status_code == 422


def test_analyze_endpoint_success():
    payload = {
        "bridge_type": "Beam Bridge",
        "span_length": 30.0,
        "width": 10.0,
        "height": 5.0,
        "soil_type": "Gravel",
        "dead_load": 1000.0,
        "live_load": 500.0,
        "wind_load": 12.0,
        "earthquake_load": 1.5,
        "thermal_expansion": 25.0,
        "fatigue_life_requirement": 50.0,
        "traffic_density": "Medium",
        "drainage_requirement": "Standard",
        "climate_condition": "Temperate",
    }
    response = client.post("/api/v1/bridge/analyze", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "prediction_id" in data
    assert "recommended_framework" in data
    assert "structural_analysis" in data
    assert "material_recommendation" in data
    assert "durability_analysis" in data
    assert "risk_assessment" in data
    assert "simulation_ready_data" in data
    assert "gemini_reasoning" in data


def test_compare_endpoint_success():
    payload = [
        {
            "bridge_type": "Beam Bridge",
            "span_length": 30.0,
            "width": 10.0,
            "height": 5.0,
            "soil_type": "Gravel",
        },
        {
            "bridge_type": "Truss Bridge",
            "span_length": 40.0,
            "width": 10.0,
            "height": 5.0,
            "soil_type": "Gravel",
        }
    ]
    response = client.post("/api/v1/bridge/compare", json=payload)
    assert response.status_code == 200
    data = response.json()
    assert "results" in data
    assert len(data["results"]) == 2
    assert "comparison_summary" in data
