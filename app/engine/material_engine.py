"""
Multi-criteria material scoring engine for bridge material recommendation.

Scores every candidate material along six weighted dimensions and returns
a sorted ranking.  Weights are dynamically adjusted for harsh climates.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from app.engine.constants import (
    CLIMATE_SEVERITY,
    MATERIAL_PROPERTIES,
)
from app.engine.structural_analyzer import StructuralAnalysisResult


# ---------------------------------------------------------------------------
# Result container
# ---------------------------------------------------------------------------

@dataclass
class MaterialScore:
    """Detailed scoring breakdown for a single candidate material."""

    material_name: str
    climate_score: float       # 0-100
    load_score: float          # 0-100
    corrosion_score: float     # 0-100
    cost_score: float          # 0-100
    lifespan_score: float      # 0-100
    fatigue_score: float       # 0-100
    total_score: float         # weighted composite 0-100
    reasoning: str = ""


# ---------------------------------------------------------------------------
# Base lifespans (years) per material – used for lifespan scoring
# ---------------------------------------------------------------------------

_BASE_LIFESPANS: dict[str, float] = {
    "Reinforced Concrete": 50,
    "Prestressed Concrete": 75,
    "Structural Steel": 100,
    "Composite Materials": 80,
    "Fiber Reinforced Polymer (FRP)": 60,
}


# ---------------------------------------------------------------------------
# Material Engine
# ---------------------------------------------------------------------------

class MaterialEngine:
    """Scores and ranks materials for a given bridge scenario.

    Usage::

        engine = MaterialEngine()
        ranked = engine.recommend(input_data, structural_result)
    """

    # Default scoring weights (must sum to 1.0)
    _DEFAULT_WEIGHTS: dict[str, float] = {
        "climate": 0.15,
        "load": 0.25,
        "corrosion": 0.15,
        "cost": 0.15,
        "lifespan": 0.15,
        "fatigue": 0.15,
    }

    # Climates that trigger coastal/tropical weight adjustment
    _HARSH_CORROSION_CLIMATES: set[str] = {"Coastal Humid", "Tropical", "Monsoon"}

    def recommend(
        self,
        input_data: dict[str, Any],
        structural_result: StructuralAnalysisResult,
    ) -> list[MaterialScore]:
        """Score all candidate materials and return them sorted (best first).

        Parameters
        ----------
        input_data:
            Bridge configuration dictionary (must include ``climate``,
            ``span_length``, and optionally ``traffic_density``).
        structural_result:
            Output of :class:`StructuralAnalyzer.analyze`.

        Returns
        -------
        list[MaterialScore]
            Descending-order ranking.  Index 0 = primary recommendation,
            index 1 = secondary recommendation.
        """
        climate: str = input_data.get("climate") or "Temperate"
        span: float = float(input_data.get("span_length") or 30)

        climate_sev = CLIMATE_SEVERITY.get(climate, CLIMATE_SEVERITY["Temperate"])
        weights = self._adjusted_weights(climate)

        required_stress = structural_result.bending_stress_mpa

        scores: list[MaterialScore] = []
        for mat_name, props in MATERIAL_PROPERTIES.items():
            cs = self._climate_score(props, climate_sev)
            ls = self._load_score(props, required_stress)
            cr = self._corrosion_score(props, climate_sev)
            co = self._cost_score(props, span)
            lf = self._lifespan_score(mat_name, climate_sev)
            fa = self._fatigue_score(props)

            total = (
                weights["climate"] * cs
                + weights["load"] * ls
                + weights["corrosion"] * cr
                + weights["cost"] * co
                + weights["lifespan"] * lf
                + weights["fatigue"] * fa
            )

            reasoning = self._build_reasoning(
                mat_name, cs, ls, cr, co, lf, fa, total, climate
            )

            scores.append(
                MaterialScore(
                    material_name=mat_name,
                    climate_score=round(cs, 1),
                    load_score=round(ls, 1),
                    corrosion_score=round(cr, 1),
                    cost_score=round(co, 1),
                    lifespan_score=round(lf, 1),
                    fatigue_score=round(fa, 1),
                    total_score=round(total, 1),
                    reasoning=reasoning,
                )
            )

        scores.sort(key=lambda s: s.total_score, reverse=True)
        return scores

    # ------------------------------------------------------------------
    # Weight adjustment
    # ------------------------------------------------------------------

    def _adjusted_weights(self, climate: str) -> dict[str, float]:
        """Increase corrosion weight for harsh-corrosion climates."""
        w = dict(self._DEFAULT_WEIGHTS)
        if climate in self._HARSH_CORROSION_CLIMATES:
            w["corrosion"] = 0.25
            w["cost"] = 0.05
        return w

    # ------------------------------------------------------------------
    # Individual dimension scorers  (each returns 0-100)
    # ------------------------------------------------------------------

    @staticmethod
    def _climate_score(
        props: dict[str, float], climate_sev: dict[str, float]
    ) -> float:
        """Penalise materials with poor corrosion resistance in corrosive
        climates and reward thermal stability in extreme-thermal climates."""
        corr_res = props["corrosion_resistance"]  # 1-10
        corr_sev = climate_sev.get("corrosion", 0.5)
        thermal_sev = climate_sev.get("thermal", 0.5)

        # Higher corrosion resistance → better score when severity is high
        corr_part = corr_res * 10 * (1 - corr_sev * 0.5)
        # Lower thermal expansion → better in high-thermal climates
        alpha = props["thermal_expansion_coeff"]
        thermal_part = max(0, 100 - alpha * 1e6 * thermal_sev * 10)
        return min(100.0, (corr_part + thermal_part) / 2.0)

    @staticmethod
    def _load_score(props: dict[str, float], required_stress: float) -> float:
        """Score based on material yield strength vs. demand."""
        fy = props["yield_strength_mpa"]
        if required_stress <= 0:
            return 100.0
        ratio = fy / required_stress
        if ratio >= 3.0:
            return 100.0
        if ratio >= 1.0:
            return 50.0 + 50.0 * (ratio - 1.0) / 2.0
        return max(0.0, ratio * 50.0)

    @staticmethod
    def _corrosion_score(
        props: dict[str, float], climate_sev: dict[str, float]
    ) -> float:
        """Material corrosion resistance weighted by climate corrosion
        severity (higher severity → more important to resist)."""
        corr_res = props["corrosion_resistance"]
        corr_sev = climate_sev.get("corrosion", 0.5)
        # When corrosion severity is 1.0, only top-rated materials score well.
        # score = resistance * 10  *  (1 - severity * (1 - resistance/10))
        penalty = corr_sev * (1 - corr_res / 10.0)
        return min(100.0, corr_res * 10.0 * (1 - penalty))

    @staticmethod
    def _cost_score(props: dict[str, float], span: float) -> float:
        """Inverse cost index, with extra penalty for heavy materials on
        long spans (material tonnage increases with span)."""
        cost_idx = props["cost_index"]          # 1-10 (higher = more expensive)
        density = props["density_kg_m3"]
        base = (10 - cost_idx) / 9.0 * 100.0   # scale to 0-100
        # Penalise heavy materials for long spans
        if span > 200:
            weight_penalty = (density / 8000.0) * (span / 2000.0) * 30.0
            base = max(0, base - weight_penalty)
        return base

    @staticmethod
    def _lifespan_score(material_name: str, climate_sev: dict[str, float]) -> float:
        """Score based on expected lifespan (higher = better), reduced by
        climate severity."""
        base = _BASE_LIFESPANS.get(material_name, 50)
        # Climate adjustment: average severity reduces lifespan
        avg_sev = sum(climate_sev.values()) / len(climate_sev) if climate_sev else 0.5
        adjusted = base * (1.0 - avg_sev * 0.3)
        return min(100.0, adjusted)

    @staticmethod
    def _fatigue_score(props: dict[str, float]) -> float:
        """Directly map fatigue_resistance (1-10) to 0-100."""
        return props["fatigue_resistance"] * 10.0

    # ------------------------------------------------------------------
    # Reasoning builder
    # ------------------------------------------------------------------

    @staticmethod
    def _build_reasoning(
        name: str,
        cs: float,
        ls: float,
        cr: float,
        co: float,
        lf: float,
        fa: float,
        total: float,
        climate: str,
    ) -> str:
        parts: list[str] = [f"{name} scores {total:.1f}/100 overall."]

        # Highlight strongest and weakest dimension
        dims = {
            "climate suitability": cs,
            "load capacity": ls,
            "corrosion resistance": cr,
            "cost efficiency": co,
            "lifespan": lf,
            "fatigue resistance": fa,
        }
        best = max(dims, key=dims.get)  # type: ignore[arg-type]
        worst = min(dims, key=dims.get)  # type: ignore[arg-type]
        parts.append(f"Strongest: {best} ({dims[best]:.0f}).")
        parts.append(f"Weakest: {worst} ({dims[worst]:.0f}).")

        if climate in {"Coastal Humid", "Tropical", "Monsoon"} and cr < 50:
            parts.append(
                "⚠ Low corrosion resistance in a high-corrosion climate."
            )

        return " ".join(parts)
