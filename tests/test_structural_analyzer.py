"""
Unit tests for app.engine.structural_analyzer.
"""

import pytest
from app.engine.structural_analyzer import StructuralAnalyzer, StructuralAnalysisResult


def test_beam_bridge_concrete_analyzer():
    analyzer = StructuralAnalyzer()
    
    input_data = {
        "bridge_type": "Beam Bridge",
        "span_length": 30.0,
        "material": "Reinforced Concrete",
        "width": 10.0,
        "height": 5.0,
        "dead_load": 500.0,
        "live_load": 300.0,
        "wind_load": 10.0,
        "earthquake_load": 1.0,
        "soil_type": "Gravel",
        "climate": "Temperate",
        "thermal_expansion": 30.0,
        "traffic_density": "Medium",
    }
    
    result = analyzer.analyze(input_data)
    
    # Check that basic output structure is filled and calculations are reasonable
    assert result.total_load_kn > 0
    assert result.distributed_load_kn_m > 0
    assert result.factored_moment_knm > 0
    assert result.factored_shear_kn > 0
    assert result.required_section_modulus_m3 > 0
    assert result.estimated_moment_of_inertia_m4 > 0
    assert result.estimated_depth_m > 0
    
    # Check that safety factor and overall status are calculated
    assert result.safety_factor_bending > 0
    assert result.safety_factor_shear > 0
    assert result.safety_factor_deflection > 0
    assert result.overall_safety_factor > 0
    assert result.status in ["SAFE", "MARGINAL", "UNSAFE"]


def test_infinite_fatigue_life_zero_stress():
    analyzer = StructuralAnalyzer()
    
    input_data = {
        "bridge_type": "Beam Bridge",
        "span_length": 30.0,
        "material": "Reinforced Concrete",
        "width": 10.0,
        "height": 5.0,
        "dead_load": 0.0,
        "live_load": 0.0,
        "wind_load": 0.0,
        "earthquake_load": 0.0,
    }
    
    result = analyzer.analyze(input_data)
    
    # Zero live load means zero stress range and infinite fatigue life
    assert result.estimated_fatigue_life_years == 999.0


def test_unsafe_bridge():
    analyzer = StructuralAnalyzer()
    
    # Very long span with huge loads, simple concrete beam should be highly unsafe
    input_data = {
        "bridge_type": "Beam Bridge",
        "span_length": 80.0,
        "material": "Reinforced Concrete",
        "width": 10.0,
        "height": 5.0,
        "dead_load": 50000.0,
        "live_load": 30000.0,
        "wind_load": 1000.0,
        "earthquake_load": 8.0,
        "soil_type": "Soft Soil",
        "climate": "Seismic Zone",
    }
    
    result = analyzer.analyze(input_data)
    assert result.status == "UNSAFE"
    assert result.overall_safety_factor < 1.0
