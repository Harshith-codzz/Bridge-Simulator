"""
Bridge Analysis Response Schemas — Pydantic v2 output models.

Every sub-section of the analysis pipeline has a dedicated model,
composed into a single ``BridgeAnalysisResponse`` that exactly matches
the required JSON output structure.
"""

from __future__ import annotations

from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Sub-section models
# ---------------------------------------------------------------------------
class RecommendedFramework(BaseModel):
    """Recommended structural framework configuration."""

    deck_structure: str = Field(
        ..., description="Deck type (e.g. 'Orthotropic Steel Deck')"
    )
    foundation_type: str = Field(
        ..., description="Foundation type (e.g. 'Pile Foundation')"
    )
    support_system: str = Field(
        ..., description="Structural support system (e.g. 'Continuous Span')"
    )
    pier_design: str = Field(
        ..., description="Pier/tower configuration"
    )
    reinforcement_pattern: str = Field(
        ..., description="Reinforcement layout description"
    )
    cable_arrangement: Optional[str] = Field(
        None,
        description="Cable layout — only for cable-stayed / suspension types",
    )
    expansion_joint_placement: str = Field(
        ..., description="Location and type of expansion joints"
    )
    drainage_system: str = Field(
        ..., description="Deck drainage system description"
    )
    aerodynamic_shape: str = Field(
        ..., description="Cross-section profile for wind performance"
    )


class StructuralAnalysisOutput(BaseModel):
    """Results of local structural engineering calculations."""

    load_distribution_efficiency: str = Field(
        ...,
        description="Load distribution metric with value and unit (e.g. '87.3%')",
    )
    stress_handling_capacity: str = Field(
        ..., description="Stress utilisation description"
    )
    deflection_prediction: str = Field(
        ..., description="Predicted deflection with limit check"
    )
    wind_resistance: str = Field(
        ..., description="Wind resistance assessment"
    )
    earthquake_resistance: str = Field(
        ..., description="Seismic performance summary"
    )
    thermal_stability: str = Field(
        ..., description="Thermal expansion / stress assessment"
    )
    fatigue_performance: str = Field(
        ..., description="Fatigue life assessment"
    )
    vibration_stability: str = Field(
        ..., description="Vibration / natural frequency assessment"
    )


class MaterialRecommendationOutput(BaseModel):
    """Material scoring and selection results."""

    primary_material: str = Field(
        ..., description="Primary structural material"
    )
    secondary_material: str = Field(
        ..., description="Secondary / complementary material"
    )
    corrosion_protection: str = Field(
        ..., description="Corrosion protection strategy"
    )


class DurabilityAnalysisOutput(BaseModel):
    """Service-life and maintenance predictions."""

    estimated_lifespan_years: float = Field(
        ..., ge=0, description="Predicted service life in years"
    )
    maintenance_interval: str = Field(
        ..., description="Recommended maintenance interval"
    )
    corrosion_risk: str = Field(
        ..., description="Corrosion risk level description"
    )
    durability_score: float = Field(
        ..., ge=0, le=100, description="Composite durability score (0-100)"
    )


class RiskAssessmentOutput(BaseModel):
    """Structural risk and reliability results."""

    failure_probability: str = Field(
        ...,
        description="Probability of failure as a percentage string (e.g. '0.012%')",
    )
    risk_level: str = Field(
        ..., description="Qualitative risk level (Low / Medium / High / Critical)"
    )
    critical_points: list[str] = Field(
        default_factory=list,
        description="List of identified structural weak points",
    )


class SimulationReadyDataOutput(BaseModel):
    """Data formatted for downstream FEA / simulation tools."""

    stress_points: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Key stress point locations with values",
    )
    load_vectors: list[dict[str, Any]] = Field(
        default_factory=list,
        description="Applied load vectors for simulation input",
    )
    dynamic_response: str = Field(
        ..., description="Dynamic response characterisation"
    )
    critical_deflection_zones: list[str] = Field(
        default_factory=list,
        description="Zones expected to exhibit maximum deflection",
    )


class GeminiReasoningOutput(BaseModel):
    """AI-generated (or fallback) reasoning output."""

    why_this_framework: str = Field(
        ..., description="Explanation of why this framework was chosen"
    )
    advantages: list[str] = Field(
        default_factory=list,
        description="Advantages of the recommended framework",
    )
    limitations: list[str] = Field(
        default_factory=list,
        description="Known limitations and trade-offs",
    )
    optimization_suggestions: list[str] = Field(
        default_factory=list,
        description="Actionable optimisation suggestions",
    )


# ---------------------------------------------------------------------------
# Top-level response model
# ---------------------------------------------------------------------------
class BridgeAnalysisResponse(BaseModel):
    """Complete analysis response — returned from ``POST /api/v1/bridge/analyze``."""

    prediction_id: str = Field(
        ..., description="Unique identifier for this analysis run"
    )
    recommended_framework: RecommendedFramework
    structural_analysis: StructuralAnalysisOutput
    material_recommendation: MaterialRecommendationOutput
    durability_analysis: DurabilityAnalysisOutput
    risk_assessment: RiskAssessmentOutput
    simulation_ready_data: SimulationReadyDataOutput
    gemini_reasoning: GeminiReasoningOutput
    validation_warnings: list[str] = Field(
        default_factory=list,
        description="Warnings from the rule-engine validation layer",
    )
    ml_confidence: float = Field(
        ...,
        ge=0,
        le=1,
        description="ML model confidence score (0.0-1.0). Set to 0.0 when ML is unavailable.",
    )
    analysis_timestamp: str = Field(
        ..., description="ISO-8601 timestamp of when the analysis was performed"
    )


# ---------------------------------------------------------------------------
# Auxiliary response models
# ---------------------------------------------------------------------------
class ValidationResponse(BaseModel):
    """Response from ``POST /api/v1/bridge/validate``."""

    is_valid: bool
    errors: list[str] = Field(default_factory=list)
    warnings: list[str] = Field(default_factory=list)
    auto_corrections: dict[str, Any] = Field(default_factory=dict)


class HealthResponse(BaseModel):
    """Response from ``GET /api/v1/health``."""

    db_connected: bool
    ml_models_loaded: bool
    gemini_available: bool
    version: str


class AnalysisHistoryItem(BaseModel):
    """Summary entry for the history list endpoint."""

    prediction_id: str
    bridge_type: str
    span_length: float
    analysis_timestamp: str
    risk_level: str
    ml_confidence: float


class ComparisonResponse(BaseModel):
    """Response from ``POST /api/v1/bridge/compare``."""

    results: list[BridgeAnalysisResponse]
    comparison_summary: dict[str, Any] = Field(
        default_factory=dict,
        description="Side-by-side summary of key metrics across configurations",
    )
