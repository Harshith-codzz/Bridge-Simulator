"""
Core structural engineering calculations for bridge analysis.

All computations are performed **locally** using standard engineering formulas
(AASHTO LRFD, classical mechanics).  No external AI calls are made here.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Any

from app.engine.constants import (
    AASHTO_LOAD_FACTORS,
    BRIDGE_TYPE_CONSTRAINTS,
    CLIMATE_SEVERITY,
    DEFLECTION_LIMITS,
    DYNAMIC_LOAD_ALLOWANCE,
    MATERIAL_PROPERTIES,
    RESISTANCE_FACTORS,
    SOIL_BEARING_CAPACITY,
    SOIL_SITE_CLASS,
)


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class StructuralAnalysisResult:
    """Complete set of computed structural values for a bridge configuration."""

    # Loads
    total_load_kn: float = 0.0
    distributed_load_kn_m: float = 0.0
    factored_moment_knm: float = 0.0
    factored_shear_kn: float = 0.0

    # Section properties
    required_section_modulus_m3: float = 0.0
    estimated_moment_of_inertia_m4: float = 0.0
    estimated_depth_m: float = 0.0

    # Stresses
    bending_stress_mpa: float = 0.0
    shear_stress_mpa: float = 0.0
    thermal_stress_mpa: float = 0.0

    # Deflection
    max_deflection_m: float = 0.0
    deflection_limit_m: float = 0.0
    deflection_ratio: float = 0.0           # actual / allowable

    # Dynamic / environmental
    wind_pressure_kpa: float = 0.0
    seismic_force_kn: float = 0.0
    natural_frequency_hz: float = 0.0

    # Fatigue
    estimated_fatigue_life_years: float = 0.0

    # Safety
    safety_factor_bending: float = 0.0
    safety_factor_shear: float = 0.0
    safety_factor_deflection: float = 0.0
    overall_safety_factor: float = 0.0

    # Overall status
    status: str = "UNKNOWN"                 # SAFE / MARGINAL / UNSAFE
    status_details: list[str] = field(default_factory=list)


# ---------------------------------------------------------------------------
# Drag-coefficient heuristic per bridge type
# ---------------------------------------------------------------------------

_DRAG_COEFFICIENTS: dict[str, float] = {
    "Beam": 1.5,
    "Arch": 1.3,
    "Truss": 1.8,
    "Suspension": 1.2,
    "Cable-Stayed": 1.2,
    "Cantilever": 1.4,
    "Tied-Arch": 1.3,
    "Box Girder": 1.1,
}

# ---------------------------------------------------------------------------
# Soil seismic amplification factors (loosely mapped from AASHTO site class)
# ---------------------------------------------------------------------------

_SOIL_AMP_FACTORS: dict[str, float] = {
    "A": 0.8,
    "B": 1.0,
    "C": 1.2,
    "D": 1.5,
    "E": 2.0,
    "F": 2.5,
}

# ---------------------------------------------------------------------------
# Bending moment multiplier per bridge type (relative to wL²/8)
# ---------------------------------------------------------------------------

_MOMENT_MULTIPLIERS: dict[str, float] = {
    "Beam": 1.0,            # simply supported baseline
    "Arch": 0.6,            # arch thrust reduces bending
    "Truss": 0.9,
    "Suspension": 0.5,      # cable system takes most bending
    "Cable-Stayed": 0.55,
    "Cantilever": 1.2,      # higher mid-span moments
    "Tied-Arch": 0.65,
    "Box Girder": 0.85,     # torsional stiffness helps
}


# ---------------------------------------------------------------------------
# Structural Analyzer
# ---------------------------------------------------------------------------

class StructuralAnalyzer:
    """Performs deterministic structural analysis using classical formulas.

    Usage::

        analyzer = StructuralAnalyzer()
        result = analyzer.analyze(input_data)
    """

    # Air density for wind pressure (kg/m³)
    _RHO_AIR: float = 1.225

    def analyze(self, input_data: dict[str, Any]) -> StructuralAnalysisResult:
        """Run the full structural analysis pipeline.

        Parameters
        ----------
        input_data:
            Bridge configuration dictionary with keys like ``span_length``,
            ``bridge_type``, ``material``, ``width``, ``height``,
            ``dead_load``, ``live_load``, ``wind_load``,
            ``earthquake_load``, ``soil_type``, ``climate``,
            ``thermal_expansion``, ``traffic_density``, etc.

        Returns
        -------
        StructuralAnalysisResult
        """
        res = StructuralAnalysisResult()

        # --- Extract inputs -------------------------------------------------
        span: float = float(input_data.get("span_length", 30))
        bridge_type: str = input_data.get("bridge_type", "Beam")
        material_name: str = input_data.get("material", "Reinforced Concrete")
        width: float = float(input_data.get("width", 10))
        height: float = float(input_data.get("height", 5))
        dead_load: float = float(input_data.get("dead_load") or 0)
        live_load: float = float(input_data.get("live_load") or 0)
        wind_load: float = float(input_data.get("wind_load") or 0)
        earthquake_load: float = float(input_data.get("earthquake_load") or 0)
        soil_type: str = input_data.get("soil_type", "Mixed Soil")
        climate: str = input_data.get("climate", "Temperate")
        thermal_expansion_val = input_data.get("thermal_expansion")
        thermal_expansion: float = float(30 if thermal_expansion_val is None else thermal_expansion_val)  # delta-T in °C

        mat = MATERIAL_PROPERTIES.get(material_name)
        if mat is None:
            mat = MATERIAL_PROPERTIES["Reinforced Concrete"]

        constraints = BRIDGE_TYPE_CONSTRAINTS.get(bridge_type)
        if constraints is None:
            constraints = BRIDGE_TYPE_CONSTRAINTS["Beam"]

        E_pa = mat["elastic_modulus_gpa"] * 1e9      # Pa
        fy_pa = mat["yield_strength_mpa"] * 1e6       # Pa
        alpha = mat["thermal_expansion_coeff"]
        density = mat["density_kg_m3"]

        # --- 1. Total load (kN) ---------------------------------------------
        im = DYNAMIC_LOAD_ALLOWANCE["strength"]       # 0.33
        dynamic_live = live_load * im
        total_load = dead_load + live_load + dynamic_live + wind_load
        res.total_load_kn = total_load

        # --- 2. Distributed load (kN/m) -------------------------------------
        w = total_load / span if span > 0 else 0.0
        res.distributed_load_kn_m = w

        # --- 3. Bending moment (kN·m) ----------------------------------------
        # Base: wL²/8, adjusted by bridge-type multiplier and Strength-I γ_LL
        gamma_ll = AASHTO_LOAD_FACTORS["Strength_I"].get("LL", 1.75)
        moment_mult = _MOMENT_MULTIPLIERS.get(bridge_type, 1.0)
        M_base = w * span**2 / 8.0
        M_factored = M_base * moment_mult * gamma_ll
        res.factored_moment_knm = M_factored

        # --- 4. Shear force (kN) ---------------------------------------------
        V_base = w * span / 2.0
        V_factored = V_base * gamma_ll
        res.factored_shear_kn = V_factored

        # --- 5. Required section modulus (m³) --------------------------------
        phi = self._get_phi(material_name)
        S_req = (M_factored * 1e3) / (phi * fy_pa) if fy_pa > 0 else 0.0
        res.required_section_modulus_m3 = S_req

        # --- 6. Estimated moment of inertia (m⁴) ----------------------------
        depth_ratio_mid = sum(constraints["typical_span_to_depth_ratio"]) / 2.0
        depth = span / depth_ratio_mid if depth_ratio_mid > 0 else 1.0
        res.estimated_depth_m = depth
        I_est = S_req * depth / 2.0 if depth > 0 else 0.0
        res.estimated_moment_of_inertia_m4 = I_est

        # --- 7. Deflection (m) -----------------------------------------------
        if E_pa > 0 and I_est > 0:
            delta = (5.0 * (w * 1e3) * span**4) / (384.0 * E_pa * I_est)
        else:
            delta = 0.0
        limit = span / DEFLECTION_LIMITS["vehicular"]  # L/800
        res.max_deflection_m = delta
        res.deflection_limit_m = limit
        res.deflection_ratio = delta / limit if limit > 0 else 0.0

        # --- 8. Bending stress (MPa) -----------------------------------------
        y = depth / 2.0
        if I_est > 0:
            sigma_b = (M_factored * 1e3 * y) / (I_est * 1e6)  # kN·m → N·m, I in m⁴
        else:
            sigma_b = 0.0
        res.bending_stress_mpa = sigma_b

        # --- 9. Shear stress (MPa) – simplified V/(b·d) ---------------------
        b = width  # metres
        d_eff = depth * 0.9  # effective depth (approx)
        if b > 0 and d_eff > 0:
            tau = (V_factored * 1e3) / (b * d_eff * 1e6)  # kN → N, area in m²
        else:
            tau = 0.0
        res.shear_stress_mpa = tau

        # --- 10. Wind pressure (kPa) ----------------------------------------
        Cd = _DRAG_COEFFICIENTS.get(bridge_type, 1.5)
        # Treat wind_load input as wind speed (m/s) for pressure calc
        V_wind = wind_load  # m/s interpretation
        P_wind = 0.5 * self._RHO_AIR * V_wind**2 * Cd / 1000.0  # kPa
        res.wind_pressure_kpa = P_wind

        # --- 11. Seismic force (kN) ------------------------------------------
        site_class = SOIL_SITE_CLASS.get(soil_type, "D")
        amp = _SOIL_AMP_FACTORS.get(site_class, 1.0)
        Csm = (earthquake_load / 10.0) * amp if earthquake_load > 0 else 0.0
        W_structure = dead_load * span * width  # kN (rough total weight)
        F_eq = Csm * W_structure
        res.seismic_force_kn = F_eq

        # --- 12. Thermal stress (MPa) ----------------------------------------
        sigma_th = (E_pa * alpha * thermal_expansion) / 1e6  # Pa → MPa
        res.thermal_stress_mpa = sigma_th

        # --- 13. Natural frequency (Hz) --------------------------------------
        mass_per_m = density * width * depth  # kg/m (approx rectangular)
        if mass_per_m > 0 and E_pa > 0 and I_est > 0 and span > 0:
            f_n = (math.pi / 2.0) * math.sqrt(
                (E_pa * I_est) / (mass_per_m * span**4)
            )
        else:
            f_n = 0.0
        res.natural_frequency_hz = f_n

        # --- 14. Fatigue life (years) ----------------------------------------
        # Simplified S-N curve: N = (C / stress_range)^m
        # Category C detail: C = 44e8 MPa³, m = 3  (AASHTO detail category C)
        stress_range = sigma_b * 0.5  # approx live-load-only stress range
        if stress_range > 0:
            C_fatigue = 44e8
            m_fatigue = 3.0
            N_cycles = (C_fatigue / stress_range) ** m_fatigue
            # Assume 1 million heavy-vehicle crossings/year as default
            traffic_cycles = self._annual_cycles(
                input_data.get("traffic_density", "Medium")
            )
            fatigue_life = N_cycles / traffic_cycles if traffic_cycles > 0 else 999.0
        else:
            fatigue_life = 999.0  # effectively infinite when no stress range
        res.estimated_fatigue_life_years = min(fatigue_life, 999.0)

        # --- 15. Safety factors ----------------------------------------------
        capacity_bending = phi * fy_pa / 1e6  # MPa
        sf_bending = capacity_bending / sigma_b if sigma_b > 0 else 10.0
        sf_shear = (
            (phi * mat["yield_strength_mpa"] * 0.6) / tau if tau > 0 else 10.0
        )
        sf_deflection = limit / delta if delta > 0 else 10.0

        res.safety_factor_bending = round(sf_bending, 3)
        res.safety_factor_shear = round(sf_shear, 3)
        res.safety_factor_deflection = round(sf_deflection, 3)
        res.overall_safety_factor = round(min(sf_bending, sf_shear, sf_deflection), 3)

        # --- 16. Overall status ---------------------------------------------
        sf_min = res.overall_safety_factor
        details: list[str] = []

        if sf_min >= 2.0:
            res.status = "SAFE"
            details.append(f"Minimum safety factor {sf_min:.2f} ≥ 2.0.")
        elif sf_min >= 1.0:
            res.status = "MARGINAL"
            details.append(
                f"Minimum safety factor {sf_min:.2f} is between 1.0 and 2.0 "
                f"— design is adequate but has limited reserve."
            )
        else:
            res.status = "UNSAFE"
            details.append(
                f"Minimum safety factor {sf_min:.2f} < 1.0 — DEMAND EXCEEDS "
                f"CAPACITY.  Redesign required."
            )

        if res.deflection_ratio > 1.0:
            res.status = "UNSAFE"
            details.append("Deflection exceeds allowable limit (L/800).")
        elif res.deflection_ratio > 0.8:
            details.append("Deflection is within 80-100 % of the limit — monitor closely.")

        if f_n > 0 and f_n < 3.0:
            details.append(
                f"Natural frequency {f_n:.2f} Hz < 3 Hz — pedestrian "
                f"resonance risk.  Consider stiffening."
            )

        res.status_details = details
        return res

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    @staticmethod
    def _get_phi(material_name: str) -> float:
        """Return the appropriate AASHTO resistance factor for flexure."""
        if "Steel" in material_name:
            return RESISTANCE_FACTORS["steel_flexure"]
        if "Prestressed" in material_name:
            return RESISTANCE_FACTORS["prestressed_flexure"]
        return RESISTANCE_FACTORS["concrete_flexure"]

    @staticmethod
    def _annual_cycles(traffic_density: str) -> float:
        """Approximate annual heavy-vehicle load cycles."""
        mapping: dict[str, float] = {
            "Low": 250_000,
            "Medium": 1_000_000,
            "High": 3_000_000,
            "Very High": 5_000_000,
        }
        return mapping.get(traffic_density, 1_000_000)
