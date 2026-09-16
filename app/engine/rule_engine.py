"""
Pre-ML validation layer for bridge engineering inputs.

Validates user-supplied parameters against engineering constraints *before*
they reach structural analysis or the AI reasoning layer.  Returns blocking
errors, informational warnings, and auto-corrections.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.engine.constants import BRIDGE_TYPE_CONSTRAINTS


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class ValidationResult:
    """Outcome of the rule-engine validation pass."""

    is_valid: bool = True
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    auto_corrections: dict[str, Any] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Span-based bridge type suggestion helper
# ---------------------------------------------------------------------------

def _suggest_bridge_type(span: float) -> str:
    """Suggest the most appropriate bridge type for a given span length (m).

    Uses midpoint-overlap heuristics when multiple types cover a span range,
    preferring simpler / more economical types for shorter spans.
    """
    if span <= 25:
        return "Beam"
    if span <= 80:
        return "Beam"
    if span <= 165:
        return "Truss"
    if span <= 300:
        return "Box Girder"
    if span <= 500:
        return "Cantilever"
    if span <= 900:
        return "Cable-Stayed"
    return "Suspension"


# ---------------------------------------------------------------------------
# Rule Engine
# ---------------------------------------------------------------------------

class RuleEngine:
    """Deterministic rule-based validator for bridge design inputs.

    Call :py:meth:`validate` with a raw input dictionary.  The method
    populates a :class:`ValidationResult` with any errors (blocking),
    warnings (informational), and auto-corrections applied in-place.
    """

    # Bridge types that inherently include seismic design provisions
    _SEISMIC_AWARE_TYPES: set[str] = {
        "Cable-Stayed",
        "Suspension",
        "Box Girder",
    }

    # Long-span threshold (metres) beyond which only cable-supported types
    # are feasible per current engineering practice.
    _LONG_SPAN_THRESHOLD: float = 500.0

    # Soil types incompatible with anchorage-heavy bridge systems
    _POOR_ANCHORAGE_SOILS: set[str] = {"Soft Soil"}

    # Bridge types requiring strong anchorage
    _ANCHORAGE_HEAVY_TYPES: set[str] = {"Suspension", "Cable-Stayed"}

    def validate(self, input_data: dict[str, Any]) -> ValidationResult:
        """Run all validation rules against *input_data*.

        Parameters
        ----------
        input_data:
            Dictionary expected to contain keys such as ``span_length``,
            ``bridge_type``, ``soil_type``, ``width``, ``height``,
            ``dead_load``, ``live_load``, ``wind_load``,
            ``earthquake_load``, ``climate``, ``traffic_density``.

        Returns
        -------
        ValidationResult
            Aggregated validation outcome.
        """
        result = ValidationResult()

        span: float = float(input_data.get("span_length", 0))
        raw_bridge_type = input_data.get("bridge_type")
        soil_type: str = input_data.get("soil_type", "Mixed Soil")
        width: float = float(input_data.get("width", 0))
        height: float = float(input_data.get("height", 0))
        dead_load: float = float(input_data.get("dead_load") or 0)
        live_load: float = float(input_data.get("live_load") or 0)
        wind_load: float = float(input_data.get("wind_load") or 0)
        earthquake_load: float = float(input_data.get("earthquake_load") or 0)
        climate: str = input_data.get("climate", "Temperate")
        traffic_density: str = input_data.get("traffic_density", "Medium")

        # --- Rule 9: Auto-correct missing bridge type ----------------------
        if not raw_bridge_type:
            suggested = _suggest_bridge_type(span)
            result.auto_corrections["bridge_type"] = suggested + " Bridge"
            result.warnings.append(
                f"No bridge type specified – auto-suggested '{suggested} Bridge' "
                f"for span {span:.1f} m."
            )
            raw_bridge_type = suggested + " Bridge"
            input_data["bridge_type"] = suggested + " Bridge"

        # Normalize by removing trailing " Bridge"
        bridge_type = raw_bridge_type
        if bridge_type.endswith(" Bridge"):
            bridge_type = bridge_type[:-7]

        # --- Rule 1: Span within bridge type range -------------------------
        constraints = BRIDGE_TYPE_CONSTRAINTS.get(bridge_type)
        if constraints is None:
            result.errors.append(
                f"Unknown bridge type '{raw_bridge_type}'. "
                f"Valid types: {', '.join(k + ' Bridge' for k in BRIDGE_TYPE_CONSTRAINTS.keys())}."
            )
        else:
            min_span = constraints["min_span"]
            max_span = constraints["max_span"]
            if span < min_span:
                result.errors.append(
                    f"Span {span:.1f} m is below the minimum ({min_span} m) "
                    f"for bridge type '{raw_bridge_type}'."
                )
            if span > max_span:
                result.errors.append(
                    f"Span {span:.1f} m exceeds the maximum ({max_span} m) "
                    f"for bridge type '{raw_bridge_type}'."
                )

        # --- Rule 2: Soil type compatibility --------------------------------
        if constraints and soil_type == "Soft Soil":
            foundation_types = constraints.get("foundation_types", [])
            # Soft soil generally requires deep foundations
            if not any(
                ft in foundation_types
                for ft in ("Pile", "Drilled Shaft", "Caisson")
            ):
                result.warnings.append(
                    f"Soil type '{soil_type}' may require deep foundations "
                    f"not typical for bridge type '{bridge_type}'."
                )

        # --- Rule 3: Positive geometric dimensions --------------------------
        if width <= 0:
            result.errors.append("Width must be greater than 0.")
        if height <= 0:
            result.errors.append("Height must be greater than 0.")
        if width >= span and span > 0:
            result.errors.append(
                f"Width ({width:.1f} m) must be less than span ({span:.1f} m)."
            )

        # --- Rule 4: Non-negative loads -------------------------------------
        for label, value in [
            ("Dead load", dead_load),
            ("Live load", live_load),
            ("Wind load", wind_load),
            ("Earthquake load", earthquake_load),
        ]:
            if value < 0:
                result.errors.append(f"{label} must be non-negative (got {value}).")

        # --- Rule 5: Long-span restriction ----------------------------------
        if span > self._LONG_SPAN_THRESHOLD and bridge_type not in {
            "Suspension",
            "Cable-Stayed",
        }:
            result.errors.append(
                f"Spans exceeding {self._LONG_SPAN_THRESHOLD} m are only "
                f"feasible for Suspension or Cable-Stayed bridges "
                f"(selected: '{bridge_type}')."
            )

        # --- Rule 6: Soft soil + anchorage-heavy types ----------------------
        if (
            soil_type in self._POOR_ANCHORAGE_SOILS
            and bridge_type in self._ANCHORAGE_HEAVY_TYPES
        ):
            result.errors.append(
                f"'{bridge_type}' bridges require strong anchorage and are "
                f"not suitable for '{soil_type}' conditions."
            )

        # --- Rule 7: Seismic warning ----------------------------------------
        if earthquake_load > 0 and climate == "Seismic Zone":
            if bridge_type not in self._SEISMIC_AWARE_TYPES:
                result.warnings.append(
                    f"Bridge type '{bridge_type}' may lack dedicated seismic "
                    f"provisions.  Consider additional seismic detailing or "
                    f"selecting a type with inherent seismic resistance."
                )

        # --- Rule 8: High traffic + very short span -------------------------
        if traffic_density == "High" and span < 10:
            result.warnings.append(
                "High traffic density on a span < 10 m may cause congestion. "
                "Consider widening the deck or adding auxiliary lanes."
            )

        # --- Finalise validity flag -----------------------------------------
        result.is_valid = len(result.errors) == 0
        return result
