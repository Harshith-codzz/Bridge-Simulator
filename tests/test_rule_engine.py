"""
Unit tests for app.engine.rule_engine.
"""

import pytest
from app.engine.rule_engine import RuleEngine, ValidationResult


def test_missing_bridge_type_auto_suggest():
    engine = RuleEngine()
    
    # Test auto-suggestion for span = 20m (should be Beam)
    input_data = {
        "span_length": 20.0,
        "width": 10.0,
        "height": 5.0,
        "soil_type": "Gravel",
    }
    
    result = engine.validate(input_data)
    assert result.is_valid is True
    assert "bridge_type" in result.auto_corrections
    assert result.auto_corrections["bridge_type"] == "Beam Bridge"
    assert input_data["bridge_type"] == "Beam Bridge"


def test_span_limits():
    engine = RuleEngine()
    
    # Beam Bridge: Typical span is up to 80m. Test span 100m.
    input_data = {
        "bridge_type": "Beam Bridge",
        "span_length": 100.0,
        "width": 10.0,
        "height": 5.0,
        "soil_type": "Gravel",
    }
    
    result = engine.validate(input_data)
    assert result.is_valid is False
    assert any("exceeds the maximum" in err for err in result.errors)


def test_negative_loads():
    engine = RuleEngine()
    
    input_data = {
        "bridge_type": "Beam Bridge",
        "span_length": 30.0,
        "width": 10.0,
        "height": 5.0,
        "soil_type": "Gravel",
        "dead_load": -100.0,
    }
    
    result = engine.validate(input_data)
    assert result.is_valid is False
    assert any("must be non-negative" in err for err in result.errors)


def test_width_greater_than_span():
    engine = RuleEngine()
    
    input_data = {
        "bridge_type": "Beam Bridge",
        "span_length": 10.0,
        "width": 15.0,
        "height": 5.0,
        "soil_type": "Gravel",
    }
    
    result = engine.validate(input_data)
    assert result.is_valid is False
    assert any("must be less than span" in err for err in result.errors)


def test_long_span_restrictions():
    engine = RuleEngine()
    
    # Spans > 500m are only for Suspension or Cable-Stayed
    input_data = {
        "bridge_type": "Truss Bridge",
        "span_length": 600.0,
        "width": 15.0,
        "height": 10.0,
        "soil_type": "Rock",
    }
    
    result = engine.validate(input_data)
    assert result.is_valid is False
    assert any("only feasible for Suspension or Cable-Stayed" in err for err in result.errors)


def test_soft_soil_poor_anchorage():
    engine = RuleEngine()
    
    # Suspension bridge in soft soil
    input_data = {
        "bridge_type": "Suspension Bridge",
        "span_length": 600.0,
        "width": 15.0,
        "height": 10.0,
        "soil_type": "Soft Soil",
    }
    
    result = engine.validate(input_data)
    assert result.is_valid is False
    assert any("require strong anchorage" in err for err in result.errors)
