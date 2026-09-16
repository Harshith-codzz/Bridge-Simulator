"""
Bridge Analysis Request Schemas — Pydantic v2 input validation.

Defines the ``BridgeAnalysisRequest`` model along with enum types for
all categorical bridge engineering parameters.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional

from pydantic import BaseModel, Field, field_validator, model_validator


# ---------------------------------------------------------------------------
# Categorical enums
# ---------------------------------------------------------------------------
class BridgeType(str, Enum):
    """Supported bridge superstructure types."""

    BEAM = "Beam Bridge"
    ARCH = "Arch Bridge"
    TRUSS = "Truss Bridge"
    SUSPENSION = "Suspension Bridge"
    CABLE_STAYED = "Cable-Stayed Bridge"
    CANTILEVER = "Cantilever Bridge"
    TIED_ARCH = "Tied-Arch Bridge"
    BOX_GIRDER = "Box Girder Bridge"


class SoilType(str, Enum):
    """Site soil classification."""

    CLAY = "Clay"
    SAND = "Sand"
    GRAVEL = "Gravel"
    ROCK = "Rock"
    SOFT_SOIL = "Soft Soil"
    MIXED_SOIL = "Mixed Soil"


class TrafficDensity(str, Enum):
    """Anticipated traffic volume category."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"
    VERY_HIGH = "Very High"


class DrainageRequirement(str, Enum):
    """Deck drainage system complexity."""

    BASIC = "Basic"
    STANDARD = "Standard"
    ADVANCED = "Advanced"


class AerodynamicStability(str, Enum):
    """Required aerodynamic performance level."""

    LOW = "Low"
    MEDIUM = "Medium"
    HIGH = "High"


# ---------------------------------------------------------------------------
# Span limits per bridge type (metres) — used for cross-field validation
# ---------------------------------------------------------------------------
_SPAN_LIMITS: dict[str, tuple[float, float]] = {
    BridgeType.BEAM.value: (6, 80),
    BridgeType.ARCH.value: (30, 500),
    BridgeType.TRUSS.value: (30, 500),
    BridgeType.SUSPENSION.value: (300, 3500),
    BridgeType.CABLE_STAYED.value: (100, 1200),
    BridgeType.CANTILEVER.value: (50, 550),
    BridgeType.TIED_ARCH.value: (50, 400),
    BridgeType.BOX_GIRDER.value: (25, 300),
}


# ---------------------------------------------------------------------------
# Request model
# ---------------------------------------------------------------------------
class BridgeAnalysisRequest(BaseModel):
    """Full input specification for a bridge analysis run.

    Fixed parameters are required; variable and optional parameters
    default to ``None`` and will be estimated or defaulted by the
    analysis engine when not supplied.
    """

    # ===== Fixed parameters (required) =====
    bridge_type: BridgeType
    span_length: float = Field(gt=0, description="Span length in metres")
    width: float = Field(gt=0, description="Deck width in metres")
    height: float = Field(gt=0, description="Height / clearance in metres")
    soil_type: SoilType

    # ===== Variable parameters (optional — ML will analyse) =====
    dead_load: Optional[float] = Field(
        None, ge=0, description="Dead load in kN"
    )
    live_load: Optional[float] = Field(
        None, ge=0, description="Live load in kN"
    )
    wind_load: Optional[float] = Field(
        None, ge=0, description="Wind load in kN/m²"
    )
    earthquake_load: Optional[float] = Field(
        None, ge=0, le=10, description="Earthquake intensity factor 0-10"
    )
    thermal_expansion: Optional[float] = Field(
        None, ge=0, description="Temperature range in °C"
    )
    fatigue_life_requirement: Optional[float] = Field(
        None, gt=0, description="Required fatigue life in years"
    )
    traffic_density: Optional[TrafficDensity] = None
    drainage_requirement: Optional[DrainageRequirement] = None
    climate_condition: Optional[str] = None
    aerodynamic_stability: Optional[AerodynamicStability] = None
    vibration_analysis: Optional[str] = None
    water_current_impact: Optional[str] = None
    durability_index: Optional[float] = Field(
        None, ge=0, le=100, description="Target durability index (0-100)"
    )

    # ===== Optional project parameters =====
    construction_budget: Optional[float] = Field(None, ge=0)
    expected_lifespan: Optional[float] = Field(None, gt=0)
    corrosion_exposure: Optional[str] = None
    flood_risk: Optional[str] = None
    maintenance_preference: Optional[str] = None
    sustainability_goals: Optional[str] = None
    smart_sensor_requirement: Optional[str] = None
    vehicle_category: Optional[str] = None
    railway_support: Optional[str] = None

    # ------------------------------------------------------------------
    # Field-level validators
    # ------------------------------------------------------------------
    @field_validator("span_length")
    @classmethod
    def span_must_be_reasonable(cls, v: float) -> float:
        """Reject obviously unreasonable span values (> 5 000 m)."""
        if v > 5000:
            raise ValueError(
                f"Span length {v} m exceeds the maximum feasible span for any "
                f"known bridge type (≈ 3 500 m for suspension bridges)."
            )
        return v

    @field_validator("width")
    @classmethod
    def width_must_be_reasonable(cls, v: float) -> float:
        """Warn on unrealistically wide decks (> 100 m)."""
        if v > 100:
            raise ValueError(
                f"Deck width {v} m is unreasonably large. Typical bridge "
                f"widths range from 3 m (pedestrian) to ~50 m (wide highway)."
            )
        return v

    @field_validator("climate_condition")
    @classmethod
    def normalise_climate(cls, v: Optional[str]) -> Optional[str]:
        """Normalise to title case if provided."""
        return v.strip().title() if v else v

    # ------------------------------------------------------------------
    # Cross-field (model-level) validators
    # ------------------------------------------------------------------
    @model_validator(mode="after")
    def validate_span_for_bridge_type(self) -> "BridgeAnalysisRequest":
        """Check that the span is within the feasible range for the
        selected bridge type."""
        limits = _SPAN_LIMITS.get(self.bridge_type.value)
        if limits:
            min_span, max_span = limits
            if self.span_length < min_span or self.span_length > max_span:
                raise ValueError(
                    f"{self.bridge_type.value} has a feasible span range of "
                    f"{min_span}–{max_span} m, but {self.span_length} m was "
                    f"specified.  Choose a different bridge type or adjust "
                    f"the span length."
                )
        return self

    @model_validator(mode="after")
    def validate_height_vs_span(self) -> "BridgeAnalysisRequest":
        """Sanity-check height relative to span — height should not
        exceed span for any practical bridge design."""
        if self.height > self.span_length * 2:
            raise ValueError(
                f"Height ({self.height} m) is more than twice the span "
                f"({self.span_length} m). This is geometrically implausible "
                f"for a bridge structure."
            )
        return self

    @model_validator(mode="after")
    def validate_loads_if_both_present(self) -> "BridgeAnalysisRequest":
        """If both dead and live loads are provided, live load should not
        dwarf dead load by an unreasonable factor."""
        if (
            self.dead_load is not None
            and self.live_load is not None
            and self.dead_load > 0
            and self.live_load > self.dead_load * 10
        ):
            raise ValueError(
                f"Live load ({self.live_load} kN) is more than 10× the dead "
                f"load ({self.dead_load} kN). This ratio is unusual — please "
                f"verify the input values."
            )
        return self

    @model_validator(mode="after")
    def validate_aerodynamic_for_long_spans(self) -> "BridgeAnalysisRequest":
        """Suspension and cable-stayed bridges with long spans should have
        aerodynamic stability specified."""
        if (
            self.bridge_type
            in (BridgeType.SUSPENSION, BridgeType.CABLE_STAYED)
            and self.span_length > 500
            and self.aerodynamic_stability is None
        ):
            # Not an error — just a note; we auto-default later
            pass
        return self

    # ------------------------------------------------------------------
    # Utility
    # ------------------------------------------------------------------
    def to_engine_dict(self) -> dict:
        """Serialise to a flat dict suitable for the engine modules."""
        data = self.model_dump()
        # Convert enum values to plain strings for engine consumption
        for key, val in data.items():
            if isinstance(val, Enum):
                data[key] = val.value
        # Also handle the bridge_type and soil_type explicitly
        data["bridge_type"] = self.bridge_type.value
        data["soil_type"] = self.soil_type.value
        if self.traffic_density:
            data["traffic_density"] = self.traffic_density.value
        if self.drainage_requirement:
            data["drainage_requirement"] = self.drainage_requirement.value
        if self.aerodynamic_stability:
            data["aerodynamic_stability"] = self.aerodynamic_stability.value
        return data
