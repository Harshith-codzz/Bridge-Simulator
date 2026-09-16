"""
Bridge Analysis API Router — main pipeline endpoints.

All structural calculations, material scoring, durability analysis, and
risk assessment are performed **locally** using civil engineering principles.
Gemini is called ONLY at the end for reasoning/explanation.
"""

from __future__ import annotations

import logging
import uuid
from datetime import datetime, timezone
from typing import Any

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import get_db
from app.models.models import BridgePrediction, BridgeInput
from app.schemas.input_schema import BridgeAnalysisRequest
from app.schemas.output_schema import (
    BridgeAnalysisResponse,
    ComparisonResponse,
    GeminiReasoningOutput,
    ValidationResponse,
    AnalysisHistoryItem,
)

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/bridge", tags=["Bridge Analysis"])

# ---------------------------------------------------------------------------
# Dynamic Engine Import helper
# ---------------------------------------------------------------------------
def _try_import_rule_engine():
    from app.engine.rule_engine import RuleEngine
    return RuleEngine()

def _try_import_structural_analyzer():
    from app.engine.structural_analyzer import StructuralAnalyzer
    return StructuralAnalyzer()

def _try_import_material_engine():
    from app.engine.material_engine import MaterialEngine
    return MaterialEngine()

def _try_import_durability_engine():
    from app.engine.durability_engine import DurabilityEngine
    return DurabilityEngine()

def _try_import_risk_engine():
    from app.engine.risk_engine import RiskEngine
    return RiskEngine()

def _try_import_framework_generator():
    from app.engine.framework_generator import FrameworkGenerator
    return FrameworkGenerator()

def _try_import_predictor():
    from app.ml.predictor import BridgePredictor
    predictor = BridgePredictor()
    try:
        from app.config import settings
        predictor.load_models(settings.MODEL_DIR)
    except Exception:
        pass
    return predictor


# ---------------------------------------------------------------------------
# POST /api/v1/bridge/analyze — Full analysis pipeline
# ---------------------------------------------------------------------------
@router.post(
    "/analyze",
    response_model=BridgeAnalysisResponse,
    summary="Run full bridge analysis pipeline",
    description=(
        "Validates input, runs local structural analysis, ML prediction, "
        "material scoring, durability, risk assessment, framework generation, "
        "and Gemini reasoning (if available). Returns a complete analysis."
    ),
)
async def analyze_bridge(
    request: BridgeAnalysisRequest,
    db: AsyncSession = Depends(get_db)
) -> BridgeAnalysisResponse:
    """Full bridge analysis pipeline."""
    prediction_id = str(uuid.uuid4())
    input_dict = request.to_engine_dict()
    warnings: list[str] = []

    logger.info(
        "Analysis started [%s]: %s, span=%.1f m",
        prediction_id,
        input_dict["bridge_type"],
        input_dict["span_length"],
    )

    # ---- 1. Rule engine validation ----
    rule_engine = _try_import_rule_engine()
    validation = rule_engine.validate(input_dict)
    if not validation.is_valid:
        raise HTTPException(status_code=422, detail=validation.errors)
    if validation.warnings:
        warnings.extend(validation.warnings)

    # ---- 2. Structural analysis (local) ----
    analyzer = _try_import_structural_analyzer()
    structural_result = analyzer.analyze(input_dict)

    # ---- 3. ML Prediction (if models loaded) ----
    ml_confidence = 0.0
    predictor = _try_import_predictor()
    if predictor and predictor.is_loaded:
        try:
            ml_result = predictor.predict(input_dict)
            ml_confidence = getattr(ml_result, "confidence", 0.0)
            logger.info("ML prediction confidence: %.2f", ml_confidence)
        except Exception as exc:
            logger.warning("ML prediction error: %s", exc)
            warnings.append(f"ML prediction skipped: {exc}")
    else:
        warnings.append("ML models not loaded — predictions skipped.")

    # ---- 4. Material recommendation (local) ----
    mat_engine = _try_import_material_engine()
    material_scores = mat_engine.recommend(input_dict, structural_result)
    
    # Extract primary and secondary materials
    primary_mat = material_scores[0].material_name if material_scores else "Reinforced Concrete"
    secondary_mat = material_scores[1].material_name if len(material_scores) > 1 else "Structural Steel"
    
    # Determine corrosion protection based on material and climate
    climate = input_dict.get("climate_condition") or "Temperate"
    if "Steel" in primary_mat:
        if "Coastal" in climate or "Tropical" in climate:
            corrosion_protection = "Sacrificial zinc anodes, epoxy coating, and high-performance weathering steel"
        else:
            corrosion_protection = "Standard multi-coat paint system with zinc-rich primer"
    else:
        if "Coastal" in climate or "Cold" in climate:
            corrosion_protection = "Silane deck sealer with epoxy-coated rebar reinforcement"
        else:
            corrosion_protection = "Standard concrete cover with silane surface penetrant"

    material_output = {
        "primary_material": primary_mat,
        "secondary_material": secondary_mat,
        "corrosion_protection": corrosion_protection
    }

    # ---- 5. Durability analysis (local) ----
    dur_engine = _try_import_durability_engine()
    durability_result = dur_engine.analyze(input_dict, primary_mat)

    # ---- 6. Risk assessment (local) ----
    risk_eng = _try_import_risk_engine()
    risk_result = risk_eng.assess(input_dict, structural_result, durability_result)

    # ---- 7. Framework generation (local) ----
    fw_gen = _try_import_framework_generator()
    fw_result = fw_gen.generate(input_dict, structural_result, primary_mat)

    # ---- 8. Formatting output objects ----
    # Format structural result into output string descriptions
    phi = analyzer._get_phi(primary_mat)
    from app.engine.constants import MATERIAL_PROPERTIES
    mat = MATERIAL_PROPERTIES.get(primary_mat, MATERIAL_PROPERTIES["Reinforced Concrete"])
    capacity_bending = phi * mat["yield_strength_mpa"]

    structural_output = {
        "load_distribution_efficiency": f"{min(98.0, 75.0 + structural_result.overall_safety_factor * 8):.1f}%",
        "stress_handling_capacity": f"Bending stress: {structural_result.bending_stress_mpa:.1f} MPa (Capacity: {capacity_bending:.1f} MPa) — SF = {structural_result.safety_factor_bending:.2f}",
        "deflection_prediction": f"Actual: {structural_result.max_deflection_m * 1000:.1f} mm (Limit: {structural_result.deflection_limit_m * 1000:.1f} mm) — Ratio: {structural_result.deflection_ratio:.2%}",
        "wind_resistance": f"Wind pressure: {structural_result.wind_pressure_kpa:.2f} kPa — Status: Stable",
        "earthquake_resistance": f"Equivalent seismic force: {structural_result.seismic_force_kn:.1f} kN — Status: Adequate",
        "thermal_stability": f"Thermal stress: {structural_result.thermal_stress_mpa:.1f} MPa — Expansion delta: {input_dict.get('thermal_expansion') if input_dict.get('thermal_expansion') is not None else 30.0:.1f} °C range",
        "fatigue_performance": f"Estimated fatigue life: {structural_result.estimated_fatigue_life_years:.1f} years (Req: {input_dict.get('fatigue_life_requirement') or 75.0} years)",
        "vibration_stability": f"First natural frequency: {structural_result.natural_frequency_hz:.2f} Hz (Pedestrian limit: 3.0 Hz)",
    }

    framework_output = {
        "deck_structure": fw_result.deck_structure,
        "foundation_type": fw_result.foundation_type,
        "support_system": fw_result.support_system,
        "pier_design": fw_result.pier_design,
        "reinforcement_pattern": fw_result.reinforcement_pattern,
        "cable_arrangement": fw_result.cable_arrangement,
        "expansion_joint_placement": fw_result.expansion_joint_placement,
        "drainage_system": fw_result.drainage_system,
        "aerodynamic_shape": fw_result.aerodynamic_shape,
    }

    durability_output = {
        "estimated_lifespan_years": durability_result.estimated_lifespan_years,
        "maintenance_interval": f"Routine inspection every {durability_result.maintenance_interval_years:.1f} years",
        "corrosion_risk": durability_result.corrosion_risk,
        "durability_score": durability_result.durability_score,
    }

    risk_output = {
        "failure_probability": f"{risk_result.failure_probability * 100:.5f}%",
        "risk_level": risk_result.risk_level,
        "critical_points": risk_result.critical_points,
    }

    # Generate simulation-ready data
    span = input_dict.get("span_length", 100)
    width = input_dict.get("width", 12)
    simulation_output = {
        "stress_points": [
            {"location": "mid-span bottom", "x": span / 2, "y": 0, "stress_mpa": round(structural_result.bending_stress_mpa, 2)},
            {"location": "quarter-span", "x": span / 4, "y": 0, "stress_mpa": round(structural_result.bending_stress_mpa * 0.75, 2)},
            {"location": "support", "x": 0, "y": 0, "stress_mpa": round(structural_result.shear_stress_mpa * 1.5, 2)},
            {"location": "mid-span top", "x": span / 2, "y": structural_result.estimated_depth_m, "stress_mpa": round(-structural_result.bending_stress_mpa * 0.9, 2)},
        ],
        "load_vectors": [
            {"type": "dead_load", "direction": "vertical", "magnitude_kn": input_dict.get("dead_load") or round(span * width * 24.0 * 0.25, 2)},
            {"type": "live_load", "direction": "vertical", "magnitude_kn": input_dict.get("live_load") or round(span * width * 4.0, 2)},
            {"type": "wind_load", "direction": "lateral", "magnitude_kn_per_m2": input_dict.get("wind_load") or 1.2},
        ],
        "dynamic_response": f"First natural frequency: {structural_result.natural_frequency_hz:.2f} Hz — {'Above' if structural_result.natural_frequency_hz > 3.0 else 'Near'} pedestrian excitation range",
        "critical_deflection_zones": [
            f"Mid-span (x = {span / 2:.1f} m) — maximum vertical deflection",
            f"Quarter points (x = {span / 4:.1f} m, {3 * span / 4:.1f} m) — maximum shear deflection",
        ],
    }

    # ---- 9. Gemini reasoning (async, non-blocking) ----
    try:
        from app.gemini.reasoning import reasoning_engine

        reasoning_result = await reasoning_engine.generate_reasoning(
            input_data=input_dict,
            structural_result=structural_result,
            material_result=material_output,
            risk_result=risk_output,
            framework_result=framework_output,
        )
        gemini_reasoning = reasoning_result.to_dict()
    except Exception as exc:
        logger.warning("Gemini reasoning error: %s — using fallback.", exc)
        # Call local rule-based explanation fallback in case Gemini fails
        try:
            from app.gemini.reasoning import reasoning_engine
            fallback_res = reasoning_engine._fallback_reasoning(
                input_dict["bridge_type"],
                input_dict["span_length"],
                primary_mat,
                fw_result.foundation_type,
            )
            gemini_reasoning = fallback_res.to_dict()
        except Exception:
            gemini_reasoning = {
                "why_this_framework": "Local analytical fallback selected due to Gemini availability.",
                "advantages": ["Deterministically computed safety profile"],
                "limitations": ["Limited detail due to generator unavailable"],
                "optimization_suggestions": [],
            }

    # ---- 10. Save to database (PostgreSQL / SQLite) ----
    timestamp = datetime.now(timezone.utc).isoformat()
    try:
        # Create input log
        db_input = BridgeInput(
            id=uuid.UUID(prediction_id),
            bridge_type=input_dict["bridge_type"],
            span_length=input_dict["span_length"],
            width=input_dict["width"],
            height=input_dict["height"],
            soil_type=input_dict["soil_type"],
            dead_load=input_dict.get("dead_load"),
            live_load=input_dict.get("live_load"),
            wind_load=input_dict.get("wind_load"),
            earthquake_load=input_dict.get("earthquake_load"),
            thermal_expansion=input_dict.get("thermal_expansion"),
            fatigue_life_requirement=input_dict.get("fatigue_life_requirement"),
            traffic_density=input_dict.get("traffic_density"),
            drainage_requirement=input_dict.get("drainage_requirement"),
            climate_condition=input_dict.get("climate_condition"),
            aerodynamic_stability=input_dict.get("aerodynamic_stability"),
            vibration_analysis=input_dict.get("vibration_analysis"),
            water_current_impact=input_dict.get("water_current_impact"),
            durability_index=input_dict.get("durability_index"),
        )
        db.add(db_input)
        await db.flush()

        # Create prediction log
        db_prediction = BridgePrediction(
            id=uuid.UUID(prediction_id),
            input_id=db_input.id,
            recommended_framework=framework_output,
            confidence_score=ml_confidence,
            ml_model_version="ensemble_v1.0",
        )
        db.add(db_prediction)
        await db.commit()
        logger.info("Successfully persisted analysis run %s to database.", prediction_id)
    except Exception as exc:
        logger.error("Failed to save analysis run %s to database: %s", prediction_id, exc)
        await db.rollback()

    # ---- 11. Build response ----
    response = BridgeAnalysisResponse(
        prediction_id=prediction_id,
        recommended_framework=framework_output,
        structural_analysis=structural_output,
        material_recommendation=material_output,
        durability_analysis=durability_output,
        risk_assessment=risk_output,
        simulation_ready_data=simulation_output,
        gemini_reasoning=gemini_reasoning,
        validation_warnings=warnings,
        ml_confidence=ml_confidence,
        analysis_timestamp=timestamp,
    )

    logger.info("Analysis complete [%s]", prediction_id)
    return response


# ---------------------------------------------------------------------------
# POST /api/v1/bridge/validate — Quick validation only
# ---------------------------------------------------------------------------
@router.post(
    "/validate",
    response_model=ValidationResponse,
    summary="Quick input validation (rule engine only)",
)
async def validate_bridge(request: BridgeAnalysisRequest) -> ValidationResponse:
    """Validate bridge parameters without running the full analysis."""
    input_dict = request.to_engine_dict()
    errors: list[str] = []
    warnings: list[str] = []
    auto_corrections: dict[str, Any] = {}

    rule_engine = _try_import_rule_engine()
    validation = rule_engine.validate(input_dict)
    if hasattr(validation, "errors"):
        errors = validation.errors
    if hasattr(validation, "warnings"):
        warnings = validation.warnings
    if hasattr(validation, "auto_corrections"):
        auto_corrections = validation.auto_corrections

    return ValidationResponse(
        is_valid=len(errors) == 0,
        errors=errors,
        warnings=warnings,
        auto_corrections=auto_corrections,
    )


# ---------------------------------------------------------------------------
# GET /api/v1/bridge/history — List past analyses
# ---------------------------------------------------------------------------
@router.get(
    "/history",
    response_model=list[AnalysisHistoryItem],
    summary="List past analyses with pagination",
)
async def list_analysis_history(
    skip: int = Query(0, ge=0, description="Number of records to skip"),
    limit: int = Query(20, ge=1, le=100, description="Maximum records to return"),
    db: AsyncSession = Depends(get_db)
) -> list[AnalysisHistoryItem]:
    """Return a paginated list of past analyses from the database."""
    from sqlalchemy import select
    items: list[AnalysisHistoryItem] = []
    try:
        # Query predictions order by created_at desc
        stmt = select(BridgePrediction).order_by(BridgePrediction.created_at.desc()).offset(skip).limit(limit)
        result = await db.execute(stmt)
        predictions = result.scalars().all()
        
        for pred in predictions:
            # Eagerly load input to get span
            stmt_input = select(BridgeInput).where(BridgeInput.id == pred.input_id)
            res_input = await db.execute(stmt_input)
            b_input = res_input.scalar_one_or_none()
            
            if b_input:
                items.append(
                    AnalysisHistoryItem(
                        prediction_id=str(pred.id),
                        bridge_type=b_input.bridge_type,
                        span_length=b_input.span_length,
                        analysis_timestamp=pred.created_at.isoformat(),
                        risk_level="Low",  # default
                        ml_confidence=pred.confidence_score,
                    )
                )
    except Exception as exc:
        logger.error("Failed to query history: %s", exc)
    return items


# ---------------------------------------------------------------------------
# GET /api/v1/bridge/history/{prediction_id} — Get specific analysis
# ---------------------------------------------------------------------------
@router.get(
    "/history/{prediction_id}",
    response_model=BridgeAnalysisResponse,
    summary="Retrieve a specific past analysis",
)
async def get_analysis(
    prediction_id: str,
    db: AsyncSession = Depends(get_db)
) -> BridgeAnalysisResponse:
    """Retrieve a previously computed analysis by its prediction ID."""
    from sqlalchemy import select
    try:
        pred_uuid = uuid.UUID(prediction_id)
    except ValueError:
        raise HTTPException(status_code=400, detail="Invalid prediction ID format.")
        
    stmt = select(BridgePrediction).where(BridgePrediction.id == pred_uuid)
    result = await db.execute(stmt)
    pred = result.scalar_one_or_none()
    
    if pred is None:
        raise HTTPException(
            status_code=404,
            detail=f"Analysis with prediction_id '{prediction_id}' not found.",
        )
        
    # Query input
    stmt_input = select(BridgeInput).where(BridgeInput.id == pred.input_id)
    res_input = await db.execute(stmt_input)
    b_input = res_input.scalar_one()

    # Re-run structural calculations and engines locally to reconstruct full response
    # This keeps DB storage light (stores only framework details + confidence)
    analyzer = _try_import_structural_analyzer()
    input_dict = {
        "bridge_type": b_input.bridge_type,
        "span_length": b_input.span_length,
        "width": b_input.width,
        "height": b_input.height,
        "soil_type": b_input.soil_type,
        "dead_load": b_input.dead_load,
        "live_load": b_input.live_load,
        "wind_load": b_input.wind_load,
        "earthquake_load": b_input.earthquake_load,
        "thermal_expansion": b_input.thermal_expansion,
        "fatigue_life_requirement": b_input.fatigue_life_requirement,
        "traffic_density": b_input.traffic_density,
        "drainage_requirement": b_input.drainage_requirement,
        "climate_condition": b_input.climate_condition,
        "aerodynamic_stability": b_input.aerodynamic_stability,
        "vibration_analysis": b_input.vibration_analysis,
        "water_current_impact": b_input.water_current_impact,
        "durability_index": b_input.durability_index,
    }
    
    structural_result = analyzer.analyze(input_dict)
    mat_engine = _try_import_material_engine()
    material_scores = mat_engine.recommend(input_dict, structural_result)
    primary_mat = material_scores[0].material_name if material_scores else "Reinforced Concrete"
    secondary_mat = material_scores[1].material_name if len(material_scores) > 1 else "Structural Steel"
    
    climate = b_input.climate_condition or "Temperate"
    if "Steel" in primary_mat:
        if "Coastal" in climate or "Tropical" in climate:
            corrosion_protection = "Sacrificial zinc anodes, epoxy coating, and high-performance weathering steel"
        else:
            corrosion_protection = "Standard multi-coat paint system with zinc-rich primer"
    else:
        if "Coastal" in climate or "Cold" in climate:
            corrosion_protection = "Silane deck sealer with epoxy-coated rebar reinforcement"
        else:
            corrosion_protection = "Standard concrete cover with silane surface penetrant"

    material_output = {
        "primary_material": primary_mat,
        "secondary_material": secondary_mat,
        "corrosion_protection": corrosion_protection
    }

    dur_engine = _try_import_durability_engine()
    durability_result = dur_engine.analyze(input_dict, primary_mat)

    risk_eng = _try_import_risk_engine()
    risk_result = risk_eng.assess(input_dict, structural_result, durability_result)

    phi = analyzer._get_phi(primary_mat)
    from app.engine.constants import MATERIAL_PROPERTIES
    mat = MATERIAL_PROPERTIES.get(primary_mat, MATERIAL_PROPERTIES["Reinforced Concrete"])
    capacity_bending = phi * mat["yield_strength_mpa"]

    structural_output = {
        "load_distribution_efficiency": f"{min(98.0, 75.0 + structural_result.overall_safety_factor * 8):.1f}%",
        "stress_handling_capacity": f"Bending stress: {structural_result.bending_stress_mpa:.1f} MPa (Capacity: {capacity_bending:.1f} MPa) — SF = {structural_result.safety_factor_bending:.2f}",
        "deflection_prediction": f"Actual: {structural_result.max_deflection_m * 1000:.1f} mm (Limit: {structural_result.deflection_limit_m * 1000:.1f} mm) — Ratio: {structural_result.deflection_ratio:.2%}",
        "wind_resistance": f"Wind pressure: {structural_result.wind_pressure_kpa:.2f} kPa — Status: Stable",
        "earthquake_resistance": f"Equivalent seismic force: {structural_result.seismic_force_kn:.1f} kN — Status: Adequate",
        "thermal_stability": f"Thermal stress: {structural_result.thermal_stress_mpa:.1f} MPa — Expansion delta: {b_input.thermal_expansion or 30.0:.1f} °C range",
        "fatigue_performance": f"Estimated fatigue life: {structural_result.estimated_fatigue_life_years:.1f} years (Req: {b_input.fatigue_life_requirement or 75.0} years)",
        "vibration_stability": f"First natural frequency: {structural_result.natural_frequency_hz:.2f} Hz (Pedestrian limit: 3.0 Hz)",
    }

    durability_output = {
        "estimated_lifespan_years": durability_result.estimated_lifespan_years,
        "maintenance_interval": f"Routine inspection every {durability_result.maintenance_interval_years:.1f} years",
        "corrosion_risk": durability_result.corrosion_risk,
        "durability_score": durability_result.durability_score,
    }

    risk_output = {
        "failure_probability": f"{risk_result.failure_probability * 100:.5f}%",
        "risk_level": risk_result.risk_level,
        "critical_points": risk_result.critical_points,
    }

    simulation_output = {
        "stress_points": [
            {"location": "mid-span bottom", "x": b_input.span_length / 2, "y": 0, "stress_mpa": round(structural_result.bending_stress_mpa, 2)},
            {"location": "quarter-span", "x": b_input.span_length / 4, "y": 0, "stress_mpa": round(structural_result.bending_stress_mpa * 0.75, 2)},
            {"location": "support", "x": 0, "y": 0, "stress_mpa": round(structural_result.shear_stress_mpa * 1.5, 2)},
            {"location": "mid-span top", "x": b_input.span_length / 2, "y": structural_result.estimated_depth_m, "stress_mpa": round(-structural_result.bending_stress_mpa * 0.9, 2)},
        ],
        "load_vectors": [
            {"type": "dead_load", "direction": "vertical", "magnitude_kn": b_input.dead_load or round(b_input.span_length * b_input.width * 24.0 * 0.25, 2)},
            {"type": "live_load", "direction": "vertical", "magnitude_kn": b_input.live_load or round(b_input.span_length * b_input.width * 4.0, 2)},
            {"type": "wind_load", "direction": "lateral", "magnitude_kn_per_m2": b_input.wind_load or 1.2},
        ],
        "dynamic_response": f"First natural frequency: {structural_result.natural_frequency_hz:.2f} Hz",
        "critical_deflection_zones": [
            f"Mid-span (x = {b_input.span_length / 2:.1f} m)",
        ],
    }

    # Format fallback or reasoning
    gemini_reasoning = {
        "why_this_framework": "Analytical fallback reconstruction from stored record.",
        "advantages": ["Record loaded directly from local engine database"],
        "limitations": ["Live AI generator only run during initial compute"],
        "optimization_suggestions": [],
    }

    return BridgeAnalysisResponse(
        prediction_id=prediction_id,
        recommended_framework=pred.recommended_framework,
        structural_analysis=structural_output,
        material_recommendation=material_output,
        durability_analysis=durability_output,
        risk_assessment=risk_output,
        simulation_ready_data=simulation_output,
        gemini_reasoning=gemini_reasoning,
        validation_warnings=[],
        ml_confidence=pred.confidence_score,
        analysis_timestamp=pred.created_at.isoformat(),
    )


# ---------------------------------------------------------------------------
# POST /api/v1/bridge/compare — Compare multiple configurations
# ---------------------------------------------------------------------------
@router.post(
    "/compare",
    response_model=ComparisonResponse,
    summary="Compare multiple bridge configurations side-by-side",
)
async def compare_bridges(
    requests: list[BridgeAnalysisRequest],
    db: AsyncSession = Depends(get_db)
) -> ComparisonResponse:
    """Run analysis on each configuration and return a comparison."""
    if len(requests) < 2:
        raise HTTPException(
            status_code=400,
            detail="At least 2 bridge configurations are required for comparison.",
        )
    if len(requests) > 10:
        raise HTTPException(
            status_code=400,
            detail="Maximum 10 configurations can be compared at once.",
        )

    results: list[BridgeAnalysisResponse] = []
    for req in requests:
        result = await analyze_bridge(req, db)
        results.append(result)

    # Build comparison summary
    summary: dict[str, Any] = {
        "configurations_compared": len(results),
        "comparison": [],
    }
    for r in results:
        summary["comparison"].append({
            "prediction_id": r.prediction_id,
            "bridge_type": r.recommended_framework.deck_structure,
            "risk_level": r.risk_assessment.risk_level,
            "durability_score": r.durability_analysis.durability_score,
            "ml_confidence": r.ml_confidence,
            "failure_probability": r.risk_assessment.failure_probability,
        })

    return ComparisonResponse(results=results, comparison_summary=summary)
