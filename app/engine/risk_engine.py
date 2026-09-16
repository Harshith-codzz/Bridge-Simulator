"""
Failure probability and risk assessment engine.

Computes a reliability index (β), maps it to a failure probability using the
complementary error function (no scipy dependency), classifies the risk level,
and identifies critical structural vulnerability points.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from app.engine.constants import CLIMATE_SEVERITY, TARGET_RELIABILITY_INDEX
from app.engine.durability_engine import DurabilityResult
from app.engine.structural_analyzer import StructuralAnalysisResult


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class RiskResult:
    """Risk assessment output for a bridge design."""

    failure_probability: float = 0.0       # P_f ∈ [0, 1]
    risk_level: str = "Medium"             # Low / Medium / High / Critical
    critical_points: list[str] = field(default_factory=list)
    reliability_index: float = 0.0         # β


# ---------------------------------------------------------------------------
# Risk Engine
# ---------------------------------------------------------------------------

class RiskEngine:
    """Assesses structural risk using a reliability-index approach.

    Usage::

        engine = RiskEngine()
        result = engine.assess(input_data, structural, durability)
    """

    # Risk thresholds on the reliability index β
    _BETA_LOW: float = 4.0
    _BETA_MEDIUM: float = 3.0
    _BETA_HIGH: float = 2.0

    def assess(
        self,
        input_data: dict[str, Any],
        structural: StructuralAnalysisResult,
        durability: DurabilityResult,
    ) -> RiskResult:
        """Perform risk assessment.

        Parameters
        ----------
        input_data:
            Original bridge configuration dict (keys: ``climate``,
            ``soil_type``, ``material``, ``wind_load``,
            ``traffic_density``, ``span_length``).
        structural:
            Output of :class:`StructuralAnalyzer.analyze`.
        durability:
            Output of :class:`DurabilityEngine.analyze`.

        Returns
        -------
        RiskResult
        """
        # --- Reliability index -----------------------------------------------
        sf = structural.overall_safety_factor
        beta = min(max(sf * 1.0, 0.0), 6.0)  # clamp to [0, 6]

        # --- Failure probability (no scipy) ----------------------------------
        # P_f = 0.5 * erfc(β / √2)
        pf = 0.5 * math.erfc(beta / math.sqrt(2.0))

        # --- Risk level classification ---------------------------------------
        if beta > self._BETA_LOW:
            risk_level = "Low"
        elif beta > self._BETA_MEDIUM:
            risk_level = "Medium"
        elif beta > self._BETA_HIGH:
            risk_level = "High"
        else:
            risk_level = "Critical"

        # --- Critical points identification ----------------------------------
        critical: list[str] = []

        climate: str = input_data.get("climate", "Temperate")
        soil: str = input_data.get("soil_type", "Mixed Soil")
        material: str = input_data.get("material", "Reinforced Concrete")
        wind_load: float = float(input_data.get("wind_load") or 0)
        traffic: str = input_data.get("traffic_density") or "Medium"
        span: float = float(input_data.get("span_length") or 30)

        # 1. Deflection near limit
        if structural.deflection_ratio > 0.8:
            critical.append("Deflection near limit")

        # 2. Low bending safety margin
        if structural.safety_factor_bending < 1.5:
            critical.append("Low safety margin in bending")

        # 3. Seismic + soft soil
        seismic_sev = CLIMATE_SEVERITY.get(climate, {}).get("seismic", 0.5)
        if seismic_sev >= 0.8 and soil in {"Soft Soil", "Clay"}:
            critical.append("Foundation vulnerability under seismic loading")

        # 4. Coastal + steel
        if climate in {"Coastal Humid", "Tropical"} and "Steel" in material:
            critical.append("Corrosion-induced strength degradation")

        # 5. Very long span
        if span > 500:
            critical.append("Aerodynamic instability risk")

        # 6. High traffic + low fatigue life
        if traffic in {"High", "Very High"} and structural.estimated_fatigue_life_years < 50:
            critical.append("Fatigue failure risk")

        # 7. High wind load
        if wind_load > 200:
            critical.append("Wind-induced vibration risk")

        return RiskResult(
            failure_probability=round(pf, 8),
            risk_level=risk_level,
            critical_points=critical,
            reliability_index=round(beta, 3),
        )
