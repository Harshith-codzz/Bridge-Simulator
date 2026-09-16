"""
Lifespan and maintenance prediction engine.

Estimates service life, maintenance intervals, corrosion risk, and an
overall durability score based on material, climate, traffic, and soil
degradation multipliers.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from app.engine.constants import CLIMATE_SEVERITY, MATERIAL_PROPERTIES


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class DurabilityResult:
    """Predicted durability profile for a bridge configuration."""

    estimated_lifespan_years: float = 0.0
    maintenance_interval_years: float = 0.0
    corrosion_risk: str = "Medium"           # Low / Medium / High
    durability_score: float = 0.0            # 0-100 composite
    degradation_factors: dict[str, float] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Base lifespans (years)
# ---------------------------------------------------------------------------

_BASE_LIFESPANS: dict[str, float] = {
    "Reinforced Concrete": 50,
    "Prestressed Concrete": 75,
    "Structural Steel": 100,
    "Composite Materials": 80,
    "Fiber Reinforced Polymer (FRP)": 60,
}

# ---------------------------------------------------------------------------
# Degradation multipliers (applied to base lifespan)
# ---------------------------------------------------------------------------

_CLIMATE_MULTIPLIERS: dict[str, float] = {
    "Arid": 1.10,
    "Temperate": 1.00,
    "Tropical": 0.80,
    "Coastal Humid": 0.70,
    "Cold/Arctic": 0.85,
    "Monsoon": 0.75,
    "Seismic Zone": 0.90,
}

_TRAFFIC_MULTIPLIERS: dict[str, float] = {
    "Low": 1.10,
    "Medium": 1.00,
    "High": 0.85,
    "Very High": 0.70,
}

_SOIL_MULTIPLIERS: dict[str, float] = {
    "Rock": 1.10,
    "Gravel": 1.00,
    "Sand": 0.95,
    "Clay": 0.90,
    "Soft Soil": 0.80,
    "Mixed Soil": 0.90,
}


# ---------------------------------------------------------------------------
# Durability Engine
# ---------------------------------------------------------------------------

class DurabilityEngine:
    """Predicts lifespan, maintenance schedule, and corrosion risk.

    Usage::

        engine = DurabilityEngine()
        result = engine.analyze(input_data, material="Structural Steel")
    """

    # Maintenance interval bounds
    _MIN_INTERVAL_YEARS: float = 2.0
    _MAX_INTERVAL_YEARS: float = 15.0

    def analyze(
        self,
        input_data: dict[str, Any],
        material: str,
    ) -> DurabilityResult:
        """Compute durability metrics for a given material and scenario.

        Parameters
        ----------
        input_data:
            Bridge configuration dictionary (keys: ``climate``,
            ``traffic_density``, ``soil_type``).
        material:
            Name of the selected material (must be a key in
            ``MATERIAL_PROPERTIES``).

        Returns
        -------
        DurabilityResult
        """
        climate: str = input_data.get("climate") or "Temperate"
        traffic: str = input_data.get("traffic_density") or "Medium"
        soil: str = input_data.get("soil_type") or "Mixed Soil"

        mat_props = MATERIAL_PROPERTIES.get(
            material, MATERIAL_PROPERTIES["Reinforced Concrete"]
        )

        # --- Degradation multipliers ----------------------------------------
        clim_mult = _CLIMATE_MULTIPLIERS.get(climate, 1.0)
        traf_mult = _TRAFFIC_MULTIPLIERS.get(traffic, 1.0)
        soil_mult = _SOIL_MULTIPLIERS.get(soil, 0.9)

        degradation_factors = {
            "climate_multiplier": clim_mult,
            "traffic_multiplier": traf_mult,
            "soil_multiplier": soil_mult,
        }

        # --- Estimated lifespan ----------------------------------------------
        base = _BASE_LIFESPANS.get(material, 50)
        estimated_life = base * clim_mult * traf_mult * soil_mult
        estimated_life = round(estimated_life, 1)

        # --- Maintenance interval --------------------------------------------
        interval = base * 0.10  # every 10% of base lifespan
        interval = max(self._MIN_INTERVAL_YEARS, min(self._MAX_INTERVAL_YEARS, interval))
        interval = round(interval, 1)

        # --- Corrosion risk ---------------------------------------------------
        climate_sev = CLIMATE_SEVERITY.get(climate, CLIMATE_SEVERITY["Temperate"])
        corr_severity = climate_sev.get("corrosion", 0.5)
        corr_resistance = mat_props["corrosion_resistance"]  # 1-10

        # Risk index: high severity + low resistance → high risk
        risk_index = corr_severity * (1.0 - corr_resistance / 10.0)
        if risk_index < 0.25:
            corrosion_risk = "Low"
        elif risk_index < 0.55:
            corrosion_risk = "Medium"
        else:
            corrosion_risk = "High"

        degradation_factors["corrosion_severity"] = corr_severity
        degradation_factors["corrosion_resistance"] = corr_resistance
        degradation_factors["corrosion_risk_index"] = round(risk_index, 3)

        # --- Durability score (0-100) ----------------------------------------
        # Composite of: lifespan contribution, maintenance frequency, corrosion
        max_possible_life = 100 * 1.1 * 1.1 * 1.1  # Steel in best conditions
        lifespan_ratio = estimated_life / max_possible_life  # 0-1 approx
        maintenance_score = 1.0 - (interval / self._MAX_INTERVAL_YEARS)
        corrosion_score = 1.0 - risk_index

        durability_score = (
            lifespan_ratio * 40
            + maintenance_score * 20
            + corrosion_score * 40
        )
        durability_score = min(100.0, max(0.0, round(durability_score, 1)))

        return DurabilityResult(
            estimated_lifespan_years=estimated_life,
            maintenance_interval_years=interval,
            corrosion_risk=corrosion_risk,
            durability_score=durability_score,
            degradation_factors=degradation_factors,
        )
