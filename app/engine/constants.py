"""
Comprehensive engineering constants for the Bridge Engineering Recommendation System.

Contains material properties, bridge type constraints, AASHTO LRFD load factors,
resistance factors, deflection limits, climate severity mappings, and soil parameters.
All values follow AASHTO LRFD Bridge Design Specifications where applicable.
"""

from __future__ import annotations

from typing import Any

# ---------------------------------------------------------------------------
# Material Properties
# ---------------------------------------------------------------------------
# Each material entry contains mechanical, thermal, and qualitative properties
# used across structural analysis, material scoring, and durability engines.

MATERIAL_PROPERTIES: dict[str, dict[str, float]] = {
    "Reinforced Concrete": {
        "density_kg_m3": 2500.0,
        "elastic_modulus_gpa": 30.0,
        "yield_strength_mpa": 30.0,       # compressive strength f'c
        "ultimate_strength_mpa": 40.0,
        "thermal_expansion_coeff": 10e-6,  # per °C
        "poisson_ratio": 0.2,
        "cost_index": 3,                   # 1-10 relative scale
        "corrosion_resistance": 5,         # 1-10
        "fatigue_resistance": 6,           # 1-10
    },
    "Prestressed Concrete": {
        "density_kg_m3": 2500.0,
        "elastic_modulus_gpa": 35.0,
        "yield_strength_mpa": 45.0,
        "ultimate_strength_mpa": 60.0,
        "thermal_expansion_coeff": 10e-6,
        "poisson_ratio": 0.2,
        "cost_index": 5,
        "corrosion_resistance": 6,
        "fatigue_resistance": 7,
    },
    "Structural Steel": {
        "density_kg_m3": 7850.0,
        "elastic_modulus_gpa": 200.0,
        "yield_strength_mpa": 345.0,       # Grade 50 steel
        "ultimate_strength_mpa": 450.0,
        "thermal_expansion_coeff": 12e-6,
        "poisson_ratio": 0.3,
        "cost_index": 6,
        "corrosion_resistance": 3,
        "fatigue_resistance": 8,
    },
    "Composite Materials": {
        "density_kg_m3": 2200.0,
        "elastic_modulus_gpa": 45.0,
        "yield_strength_mpa": 250.0,
        "ultimate_strength_mpa": 400.0,
        "thermal_expansion_coeff": 8e-6,
        "poisson_ratio": 0.25,
        "cost_index": 8,
        "corrosion_resistance": 8,
        "fatigue_resistance": 9,
    },
    "Fiber Reinforced Polymer (FRP)": {
        "density_kg_m3": 1800.0,
        "elastic_modulus_gpa": 40.0,
        "yield_strength_mpa": 500.0,
        "ultimate_strength_mpa": 800.0,
        "thermal_expansion_coeff": 6e-6,
        "poisson_ratio": 0.28,
        "cost_index": 9,
        "corrosion_resistance": 10,
        "fatigue_resistance": 9,
    },
}

# ---------------------------------------------------------------------------
# Bridge Type Constraints
# ---------------------------------------------------------------------------
# Defines allowable span ranges, typical depth ratios, and compatible
# sub-components for each bridge superstructure type.

BRIDGE_TYPE_CONSTRAINTS: dict[str, dict[str, Any]] = {
    "Beam": {
        "min_span": 5,
        "max_span": 80,
        "typical_span_to_depth_ratio": (15, 25),
        "deck_types": ["Concrete Slab", "Composite"],
        "foundation_types": ["Spread Footing", "Pile"],
        "support_systems": ["Simply Supported", "Continuous"],
    },
    "Arch": {
        "min_span": 20,
        "max_span": 490,
        "typical_span_to_depth_ratio": (20, 40),
        "deck_types": ["Concrete Slab", "Steel Orthotropic"],
        "foundation_types": ["Spread Footing on Rock", "Caisson"],
        "support_systems": ["Fixed Arch", "Two-Hinged", "Three-Hinged"],
    },
    "Truss": {
        "min_span": 15,
        "max_span": 165,
        "typical_span_to_depth_ratio": (8, 12),
        "deck_types": ["Concrete Slab", "Steel Orthotropic"],
        "foundation_types": ["Pile", "Drilled Shaft"],
        "support_systems": ["Simply Supported", "Continuous"],
    },
    "Suspension": {
        "min_span": 100,
        "max_span": 2100,
        "typical_span_to_depth_ratio": (10, 15),  # for stiffening girder
        "deck_types": ["Steel Orthotropic", "Composite"],
        "foundation_types": ["Caisson", "Drilled Shaft"],
        "support_systems": ["Earth-Anchored", "Self-Anchored"],
    },
    "Cable-Stayed": {
        "min_span": 50,
        "max_span": 900,
        "typical_span_to_depth_ratio": (15, 25),
        "deck_types": ["Concrete Slab", "Composite", "Steel Orthotropic"],
        "foundation_types": ["Pile", "Drilled Shaft", "Caisson"],
        "support_systems": ["Fan", "Harp", "Semi-Fan"],
    },
    "Cantilever": {
        "min_span": 20,
        "max_span": 500,
        "typical_span_to_depth_ratio": (15, 20),
        "deck_types": ["Concrete Slab", "Steel Orthotropic"],
        "foundation_types": ["Pile", "Caisson"],
        "support_systems": ["Balanced Cantilever", "Propped"],
    },
    "Tied-Arch": {
        "min_span": 30,
        "max_span": 400,
        "typical_span_to_depth_ratio": (5, 8),   # rise-to-span ratio
        "deck_types": ["Composite", "Concrete Slab"],
        "foundation_types": ["Pile", "Spread Footing"],
        "support_systems": ["Tied", "Network Tied"],
    },
    "Box Girder": {
        "min_span": 25,
        "max_span": 300,
        "typical_span_to_depth_ratio": (18, 25),
        "deck_types": ["Integral Box", "Composite"],
        "foundation_types": ["Pile", "Spread Footing", "Drilled Shaft"],
        "support_systems": ["Continuous", "Simply Supported"],
    },
}

# ---------------------------------------------------------------------------
# AASHTO LRFD Load Combination Factors
# ---------------------------------------------------------------------------
# AASHTO LRFD Table 3.4.1-1  (simplified representative values).
# Keys per combination: DC (dead-component), DW (dead-wearing surface),
# LL (live load), WS (wind on structure), WL (wind on live load),
# EQ (earthquake).  Missing keys default to 0.0 at the consumer side.

AASHTO_LOAD_FACTORS: dict[str, dict[str, float]] = {
    "Strength_I": {
        "DC": 1.25,
        "DW": 1.50,
        "LL": 1.75,
    },
    "Strength_III": {
        "DC": 1.25,
        "DW": 1.50,
        "WS": 1.0,
    },
    "Strength_V": {
        "DC": 1.25,
        "DW": 1.50,
        "LL": 1.35,
        "WS": 0.40,
    },
    "Extreme_Event_I": {
        "DC": 1.25,
        "DW": 1.50,
        "EQ": 1.0,
    },
    "Service_I": {
        "DC": 1.0,
        "DW": 1.0,
        "LL": 1.0,
        "WS": 0.30,
    },
    "Fatigue_I": {
        "LL": 1.75,
    },
}

# ---------------------------------------------------------------------------
# Resistance (Phi) Factors  — AASHTO LRFD §5 / §6
# ---------------------------------------------------------------------------

RESISTANCE_FACTORS: dict[str, float] = {
    "steel_flexure": 1.0,
    "steel_shear": 1.0,
    "steel_compression": 0.90,
    "steel_tension_yield": 0.95,
    "concrete_flexure": 0.90,
    "concrete_shear": 0.90,
    "concrete_compression": 0.75,
    "prestressed_flexure": 1.0,
}

# ---------------------------------------------------------------------------
# Deflection Limits  (span / value)
# ---------------------------------------------------------------------------

DEFLECTION_LIMITS: dict[str, int] = {
    "vehicular": 800,       # L / 800
    "pedestrian": 1000,     # L / 1000
}

# ---------------------------------------------------------------------------
# Dynamic Load Allowance (IM)  — AASHTO LRFD §3.6.2
# ---------------------------------------------------------------------------

DYNAMIC_LOAD_ALLOWANCE: dict[str, float] = {
    "strength": 0.33,
    "fatigue": 0.15,
}

# ---------------------------------------------------------------------------
# Target Reliability Index  — AASHTO LRFD §1.3.2
# ---------------------------------------------------------------------------

TARGET_RELIABILITY_INDEX: float = 3.5

# ---------------------------------------------------------------------------
# Climate Severity Multipliers
# ---------------------------------------------------------------------------
# Severity scales (0-1) for different environmental hazards per climate zone.

CLIMATE_SEVERITY: dict[str, dict[str, float]] = {
    "Arid": {
        "corrosion": 0.3,
        "wind": 0.5,
        "thermal": 0.8,
        "seismic": 0.5,
    },
    "Temperate": {
        "corrosion": 0.5,
        "wind": 0.6,
        "thermal": 0.6,
        "seismic": 0.5,
    },
    "Tropical": {
        "corrosion": 0.8,
        "wind": 0.9,
        "thermal": 0.7,
        "seismic": 0.5,
    },
    "Coastal Humid": {
        "corrosion": 1.0,
        "wind": 0.8,
        "thermal": 0.5,
        "seismic": 0.5,
    },
    "Cold/Arctic": {
        "corrosion": 0.6,
        "wind": 0.7,
        "thermal": 1.0,
        "seismic": 0.4,
    },
    "Monsoon": {
        "corrosion": 0.9,
        "wind": 1.0,
        "thermal": 0.6,
        "seismic": 0.5,
    },
    "Seismic Zone": {
        "corrosion": 0.5,
        "wind": 0.6,
        "thermal": 0.6,
        "seismic": 1.0,
    },
}

# ---------------------------------------------------------------------------
# Soil Bearing Capacity  (kPa, allowable)
# ---------------------------------------------------------------------------

SOIL_BEARING_CAPACITY: dict[str, float] = {
    "Rock": 4000.0,
    "Gravel": 600.0,
    "Sand": 300.0,
    "Clay": 200.0,
    "Soft Soil": 75.0,
    "Mixed Soil": 250.0,
}

# ---------------------------------------------------------------------------
# AASHTO Seismic Site Classification  — AASHTO §3.10.3
# ---------------------------------------------------------------------------

SOIL_SITE_CLASS: dict[str, str] = {
    "Rock": "A",
    "Gravel": "C",
    "Sand": "D",
    "Clay": "E",
    "Soft Soil": "F",
    "Mixed Soil": "D",
}
