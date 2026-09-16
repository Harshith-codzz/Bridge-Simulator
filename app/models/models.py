"""
Bridge Engineering Recommendation System - ORM Models

All nine domain models live here. Each table uses platform-independent GUID
primary keys and UTC-timestamped ``created_at`` columns. Foreign-key relationships
are set up so that SQLAlchemy can eagerly/lazily load related objects as needed.
Compatible with both PostgreSQL and SQLite.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Optional

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.types import JSON
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base, GUID


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _utcnow() -> datetime:
    """Return the current UTC timestamp (timezone-aware)."""
    return datetime.now(timezone.utc)


def _pk_uuid() -> uuid.UUID:
    """Generate a new UUID4 for use as a primary key."""
    return uuid.uuid4()


# ---------------------------------------------------------------------------
# 1. User
# ---------------------------------------------------------------------------
class User(Base):
    """Application user."""

    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    email: Mapped[str] = mapped_column(String(255), unique=True, nullable=False)
    password_hash: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    bridge_inputs: Mapped[list["BridgeInput"]] = relationship(
        back_populates="user", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<User {self.email}>"


# ---------------------------------------------------------------------------
# 2. BridgeInput
# ---------------------------------------------------------------------------
class BridgeInput(Base):
    """Raw engineering parameters submitted for analysis."""

    __tablename__ = "bridge_inputs"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    user_id: Mapped[Optional[uuid.UUID]] = mapped_column(
        GUID, ForeignKey("users.id"), nullable=True
    )

    # --- core geometry ---
    bridge_type: Mapped[str] = mapped_column(String(100), nullable=False)
    span_length: Mapped[float] = mapped_column(Float, nullable=False)
    width: Mapped[float] = mapped_column(Float, nullable=False)
    height: Mapped[float] = mapped_column(Float, nullable=False)
    soil_type: Mapped[str] = mapped_column(String(100), nullable=False)

    # --- loads ---
    dead_load: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    live_load: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    wind_load: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    earthquake_load: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # --- environmental / advanced ---
    thermal_expansion: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    fatigue_life_requirement: Mapped[Optional[float]] = mapped_column(
        Float, nullable=True
    )
    traffic_density: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    drainage_requirement: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    climate_condition: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    aerodynamic_stability: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    vibration_analysis: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    water_current_impact: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    durability_index: Mapped[Optional[float]] = mapped_column(Float, nullable=True)

    # --- project constraints ---
    construction_budget: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    expected_lifespan: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    corrosion_exposure: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    flood_risk: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    maintenance_preference: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    sustainability_goals: Mapped[Optional[str]] = mapped_column(
        String(255), nullable=True
    )
    smart_sensor_requirement: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )

    # --- traffic / usage ---
    vehicle_category: Mapped[Optional[str]] = mapped_column(
        String(100), nullable=True
    )
    railway_support: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    user: Mapped[Optional["User"]] = relationship(back_populates="bridge_inputs")
    predictions: Mapped[list["BridgePrediction"]] = relationship(
        back_populates="bridge_input", cascade="all, delete-orphan"
    )

    def __repr__(self) -> str:
        return f"<BridgeInput {self.bridge_type} span={self.span_length}m>"


# ---------------------------------------------------------------------------
# 3. BridgePrediction
# ---------------------------------------------------------------------------
class BridgePrediction(Base):
    """ML-generated prediction / recommendation for a given input."""

    __tablename__ = "bridge_predictions"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    input_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("bridge_inputs.id"), nullable=False
    )
    recommended_framework: Mapped[Any] = mapped_column(JSON, nullable=False)
    confidence_score: Mapped[float] = mapped_column(Float, nullable=False)
    ml_model_version: Mapped[str] = mapped_column(String(50), nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    bridge_input: Mapped["BridgeInput"] = relationship(back_populates="predictions")
    structural_analysis: Mapped[Optional["StructuralAnalysis"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", uselist=False
    )
    material_recommendation: Mapped[Optional["MaterialRecommendation"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", uselist=False
    )
    durability_analysis: Mapped[Optional["DurabilityAnalysis"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", uselist=False
    )
    simulation_result: Mapped[Optional["SimulationResult"]] = relationship(
        back_populates="prediction", cascade="all, delete-orphan", uselist=False
    )

    def __repr__(self) -> str:
        return f"<BridgePrediction conf={self.confidence_score:.2f}>"


# ---------------------------------------------------------------------------
# 4. StructuralAnalysis
# ---------------------------------------------------------------------------
class StructuralAnalysis(Base):
    """AASHTO LRFD structural check results."""

    __tablename__ = "structural_analyses"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("bridge_predictions.id"), nullable=False
    )

    load_distribution_efficiency: Mapped[float] = mapped_column(Float, nullable=False)
    bending_moment: Mapped[float] = mapped_column(Float, nullable=False)
    shear_force: Mapped[float] = mapped_column(Float, nullable=False)
    deflection: Mapped[float] = mapped_column(Float, nullable=False)
    deflection_limit: Mapped[float] = mapped_column(Float, nullable=False)
    deflection_passed: Mapped[bool] = mapped_column(Boolean, nullable=False)
    wind_resistance: Mapped[str] = mapped_column(String(50), nullable=False)
    seismic_stability: Mapped[str] = mapped_column(String(50), nullable=False)
    thermal_stress: Mapped[float] = mapped_column(Float, nullable=False)
    vibration_frequency: Mapped[float] = mapped_column(Float, nullable=False)
    fatigue_life_cycles: Mapped[float] = mapped_column(Float, nullable=False)
    compression_stress: Mapped[float] = mapped_column(Float, nullable=False)
    tension_stress: Mapped[float] = mapped_column(Float, nullable=False)
    safety_factor: Mapped[float] = mapped_column(Float, nullable=False)
    overall_status: Mapped[str] = mapped_column(String(50), nullable=False)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    prediction: Mapped["BridgePrediction"] = relationship(
        back_populates="structural_analysis"
    )

    def __repr__(self) -> str:
        return f"<StructuralAnalysis status={self.overall_status}>"


# ---------------------------------------------------------------------------
# 5. MaterialRecommendation
# ---------------------------------------------------------------------------
class MaterialRecommendation(Base):
    """AI-assisted material selection recommendation."""

    __tablename__ = "material_recommendations"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("bridge_predictions.id"), nullable=False
    )

    primary_material: Mapped[str] = mapped_column(String(100), nullable=False)
    secondary_material: Mapped[str] = mapped_column(String(100), nullable=False)
    corrosion_protection: Mapped[str] = mapped_column(String(255), nullable=False)
    material_scores: Mapped[Any] = mapped_column(JSON, nullable=True)
    reasoning: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    prediction: Mapped["BridgePrediction"] = relationship(
        back_populates="material_recommendation"
    )

    def __repr__(self) -> str:
        return f"<MaterialRecommendation {self.primary_material}>"


# ---------------------------------------------------------------------------
# 6. DurabilityAnalysis
# ---------------------------------------------------------------------------
class DurabilityAnalysis(Base):
    """Long-term durability and maintenance projection."""

    __tablename__ = "durability_analyses"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("bridge_predictions.id"), nullable=False
    )

    estimated_lifespan_years: Mapped[float] = mapped_column(Float, nullable=False)
    maintenance_interval_years: Mapped[float] = mapped_column(Float, nullable=False)
    corrosion_risk: Mapped[str] = mapped_column(String(50), nullable=False)
    flood_risk_level: Mapped[str] = mapped_column(String(50), nullable=False)
    durability_score: Mapped[float] = mapped_column(Float, nullable=False)
    degradation_factors: Mapped[Any] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    prediction: Mapped["BridgePrediction"] = relationship(
        back_populates="durability_analysis"
    )

    def __repr__(self) -> str:
        return f"<DurabilityAnalysis score={self.durability_score:.1f}>"


# ---------------------------------------------------------------------------
# 7. SimulationResult
# ---------------------------------------------------------------------------
class SimulationResult(Base):
    """Finite-element / dynamic simulation outputs."""

    __tablename__ = "simulation_results"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )
    prediction_id: Mapped[uuid.UUID] = mapped_column(
        GUID, ForeignKey("bridge_predictions.id"), nullable=False
    )

    stress_points: Mapped[Any] = mapped_column(JSON, nullable=True)
    load_vectors: Mapped[Any] = mapped_column(JSON, nullable=True)
    dynamic_response: Mapped[str] = mapped_column(String(255), nullable=False)
    critical_deflection_zones: Mapped[Any] = mapped_column(JSON, nullable=True)
    natural_frequency: Mapped[float] = mapped_column(Float, nullable=False)
    mode_shapes: Mapped[Any] = mapped_column(JSON, nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    # --- relationships ---
    prediction: Mapped["BridgePrediction"] = relationship(
        back_populates="simulation_result"
    )

    def __repr__(self) -> str:
        return f"<SimulationResult freq={self.natural_frequency:.2f} Hz>"


# ---------------------------------------------------------------------------
# 8. HistoricalBridgeData
# ---------------------------------------------------------------------------
class HistoricalBridgeData(Base):
    """Reference dataset of real-world bridges for ML training."""

    __tablename__ = "historical_bridge_data"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )

    bridge_name: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    bridge_type: Mapped[str] = mapped_column(String(100), nullable=False)
    span_length: Mapped[float] = mapped_column(Float, nullable=False)
    width: Mapped[float] = mapped_column(Float, nullable=False)
    material: Mapped[str] = mapped_column(String(100), nullable=False)
    soil_type: Mapped[str] = mapped_column(String(100), nullable=False)
    climate: Mapped[str] = mapped_column(String(100), nullable=False)
    total_load: Mapped[float] = mapped_column(Float, nullable=False)
    performance_score: Mapped[float] = mapped_column(Float, nullable=False)
    failure_data: Mapped[Any] = mapped_column(JSON, nullable=True)
    year_built: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    country: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow
    )

    def __repr__(self) -> str:
        return f"<HistoricalBridgeData {self.bridge_name or self.bridge_type}>"


# ---------------------------------------------------------------------------
# 9. EngineeringConstraint
# ---------------------------------------------------------------------------
class EngineeringConstraint(Base):
    """AASHTO-derived feasibility constraints per bridge type."""

    __tablename__ = "engineering_constraints"

    id: Mapped[uuid.UUID] = mapped_column(
        GUID, primary_key=True, default=_pk_uuid
    )

    bridge_type: Mapped[str] = mapped_column(
        String(100), unique=True, nullable=False
    )
    min_span: Mapped[float] = mapped_column(Float, nullable=False)
    max_span: Mapped[float] = mapped_column(Float, nullable=False)
    max_load_per_meter: Mapped[float] = mapped_column(Float, nullable=False)
    compatible_soils: Mapped[Any] = mapped_column(JSON, nullable=False)
    compatible_materials: Mapped[Any] = mapped_column(JSON, nullable=False)
    notes: Mapped[Optional[str]] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return f"<EngineeringConstraint {self.bridge_type}>"
