"""
Intelligent framework recommendation generator.

Produces a complete structural framework recommendation (deck, foundation,
support system, pier design, reinforcement, cables, joints, drainage,
aerodynamics) using rule-based logic driven by bridge type constraints,
soil capacity, span length, and material selection.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.engine.constants import (
    BRIDGE_TYPE_CONSTRAINTS,
    SOIL_BEARING_CAPACITY,
)
from app.engine.structural_analyzer import StructuralAnalysisResult


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class FrameworkRecommendation:
    """Complete structural framework prescription for a bridge."""

    deck_structure: str = ""
    foundation_type: str = ""
    support_system: str = ""
    pier_design: str = ""
    reinforcement_pattern: str = ""
    cable_arrangement: str | None = None
    expansion_joint_placement: str = ""
    drainage_system: str = ""
    aerodynamic_shape: str = ""


# ---------------------------------------------------------------------------
# Framework Generator
# ---------------------------------------------------------------------------

class FrameworkGenerator:
    """Generates a complete structural framework recommendation.

    Usage::

        gen = FrameworkGenerator()
        fw = gen.generate(input_data, structural_result, material="Structural Steel")
    """

    def generate(
        self,
        input_data: dict[str, Any],
        structural: StructuralAnalysisResult,
        material: str,
    ) -> FrameworkRecommendation:
        """Build a framework recommendation.

        Parameters
        ----------
        input_data:
            Bridge configuration dict (keys: ``bridge_type``,
            ``span_length``, ``width``, ``soil_type``, ``climate``,
            ``thermal_expansion``).
        structural:
            Completed structural analysis result.
        material:
            Selected material name.

        Returns
        -------
        FrameworkRecommendation
        """
        bridge_type: str = input_data.get("bridge_type") or "Beam"
        if bridge_type.endswith(" Bridge"):
            bridge_type = bridge_type[:-7]
        span: float = float(input_data.get("span_length") or 30)
        width: float = float(input_data.get("width") or 10)
        soil_type: str = input_data.get("soil_type") or "Mixed Soil"
        climate: str = input_data.get("climate") or "Temperate"
        
        thermal_expansion_val = input_data.get("thermal_expansion")
        thermal_expansion: float = float(30 if thermal_expansion_val is None else thermal_expansion_val)

        constraints = BRIDGE_TYPE_CONSTRAINTS.get(
            bridge_type, BRIDGE_TYPE_CONSTRAINTS["Beam"]
        )

        deck = self._pick_deck(constraints, span, material)
        foundation = self._pick_foundation(constraints, soil_type, structural)
        support = self._pick_support(constraints, span)
        pier = self._pick_pier(width)
        reinforcement = self._pick_reinforcement(material)
        cable = self._pick_cable(bridge_type, span)
        joints = self._pick_expansion_joints(span, thermal_expansion)
        drainage = self._pick_drainage(climate)
        aero = self._pick_aerodynamic(bridge_type, span)

        return FrameworkRecommendation(
            deck_structure=deck,
            foundation_type=foundation,
            support_system=support,
            pier_design=pier,
            reinforcement_pattern=reinforcement,
            cable_arrangement=cable,
            expansion_joint_placement=joints,
            drainage_system=drainage,
            aerodynamic_shape=aero,
        )

    # ------------------------------------------------------------------
    # Component selectors
    # ------------------------------------------------------------------

    @staticmethod
    def _pick_deck(
        constraints: dict[str, Any], span: float, material: str
    ) -> str:
        """Select deck type from allowable options based on span & material."""
        options: list[str] = constraints.get("deck_types", ["Concrete Slab"])

        # Prefer composite / steel orthotropic for longer spans or steel material
        if "Steel" in material and "Steel Orthotropic" in options:
            return "Steel Orthotropic"
        if span > 200 and "Steel Orthotropic" in options:
            return "Steel Orthotropic"
        if "Composite" in material and "Composite" in options:
            return "Composite"
        if span > 100 and "Composite" in options:
            return "Composite"
        # Default to first listed option
        return options[0]

    @staticmethod
    def _pick_foundation(
        constraints: dict[str, Any],
        soil_type: str,
        structural: StructuralAnalysisResult,
    ) -> str:
        """Select foundation type based on soil bearing capacity vs load."""
        options: list[str] = constraints.get("foundation_types", ["Pile"])
        bearing = SOIL_BEARING_CAPACITY.get(soil_type, 250)

        # Rough demand: total load spread over assumed footing area (kPa)
        demand = structural.total_load_kn / 100.0  # simplified kPa proxy

        if bearing >= demand and "Spread Footing" in options:
            return "Spread Footing"
        if bearing >= demand and "Spread Footing on Rock" in options:
            return "Spread Footing on Rock"
        if "Drilled Shaft" in options and soil_type in {"Clay", "Mixed Soil"}:
            return "Drilled Shaft"
        if "Caisson" in options and soil_type in {"Soft Soil", "Sand"}:
            return "Caisson"
        # Deep foundation fallback
        if "Pile" in options:
            return "Pile"
        return options[0]

    @staticmethod
    def _pick_support(constraints: dict[str, Any], span: float) -> str:
        """Pick support system; prefer continuous for longer spans."""
        options: list[str] = constraints.get("support_systems", ["Simply Supported"])

        if span > 60 and "Continuous" in options:
            return "Continuous"
        if span > 200 and len(options) > 1:
            # For cable systems, pick last (e.g., Semi-Fan, Self-Anchored)
            return options[-1]
        return options[0]

    @staticmethod
    def _pick_pier(width: float) -> str:
        """Pier design based on deck width."""
        if width < 15:
            return "Single Column"
        if width <= 30:
            return "Multi-Column"
        return "Wall Pier"

    @staticmethod
    def _pick_reinforcement(material: str) -> str:
        """Map material to reinforcement pattern."""
        mapping: dict[str, str] = {
            "Reinforced Concrete": "Standard Rebar Grid",
            "Prestressed Concrete": "Post-Tensioned Tendons",
            "Structural Steel": "Welded Steel Plates",
            "Composite Materials": "Carbon Fiber Wrapping",
            "Fiber Reinforced Polymer (FRP)": "Carbon Fiber Wrapping",
        }
        return mapping.get(material, "Standard Rebar Grid")

    @staticmethod
    def _pick_cable(bridge_type: str, span: float) -> str | None:
        """Cable arrangement — only for cable-supported types."""
        if bridge_type == "Cable-Stayed":
            if span < 200:
                return "Fan"
            if span < 500:
                return "Semi-Fan"
            return "Harp"
        if bridge_type == "Suspension":
            return "Main Cable + Suspenders"
        return None

    @staticmethod
    def _pick_expansion_joints(span: float, delta_t: float) -> str:
        """Expansion joint placement strategy."""
        if span > 100:
            joint_spacing = f"every {span / 3:.0f} m (L/3)"
        else:
            joint_spacing = "at abutments only"

        if delta_t > 30:
            return f"Modular expansion joints {joint_spacing} (thermal range > 30 °C)"
        return f"Strip seal joints {joint_spacing}"

    @staticmethod
    def _pick_drainage(climate: str) -> str:
        """Drainage system recommendation by climate."""
        if climate in {"Arid"}:
            return "Surface Drainage"
        if climate in {"Monsoon", "Tropical"}:
            return "Advanced Pump-Assisted Drainage"
        return "Integrated Scupper System"

    @staticmethod
    def _pick_aerodynamic(bridge_type: str, span: float) -> str:
        """Aerodynamic shaping recommendation."""
        if span > 300:
            return "Streamlined Box Section"
        if bridge_type in {"Suspension", "Cable-Stayed"}:
            return "Wind Fairings"
        return "Standard"
