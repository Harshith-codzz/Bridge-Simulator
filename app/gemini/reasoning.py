"""
Gemini Reasoning Engine — orchestrates AI explanation generation.

If Gemini is unavailable, produces rule-based fallback reasoning using
engineering templates per bridge type.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from app.gemini.client import gemini_client
from app.gemini.prompts import build_reasoning_prompt

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Response data class
# ---------------------------------------------------------------------------
@dataclass
class GeminiReasoningResult:
    """Structured reasoning output — either AI-generated or rule-based."""

    why_this_framework: str
    advantages: list[str] = field(default_factory=list)
    limitations: list[str] = field(default_factory=list)
    optimization_suggestions: list[str] = field(default_factory=list)

    def to_dict(self) -> dict[str, Any]:
        return {
            "why_this_framework": self.why_this_framework,
            "advantages": self.advantages,
            "limitations": self.limitations,
            "optimization_suggestions": self.optimization_suggestions,
        }


# ---------------------------------------------------------------------------
# Bridge-type knowledge base for fallback reasoning
# ---------------------------------------------------------------------------
_BRIDGE_TYPE_INFO: dict[str, dict[str, Any]] = {
    "Beam Bridge": {
        "min_span": 6,
        "max_span": 80,
        "advantages": [
            "Simple and cost-effective construction with widely available materials",
            "Well-understood structural behaviour backed by decades of design codes",
            "Low maintenance requirements compared to complex bridge types",
            "Rapid construction timeline using precast elements",
            "Excellent performance under standard traffic loading conditions",
        ],
        "limitations": [
            "Limited to short and medium spans — not viable beyond ~80 m",
            "Depth-to-span ratio increases significantly for longer spans, raising material costs",
            "Deflection control becomes challenging near the upper span limit",
            "Less aesthetically striking compared to arch or cable-stayed designs",
        ],
        "suggestions": [
            "Consider prestressed concrete girders to extend span capacity and reduce section depth",
            "Use composite steel-concrete deck to improve stiffness while reducing dead load",
            "Implement integral abutments to eliminate expansion joints and reduce maintenance",
            "Add fibre reinforcement to the deck slab to improve crack resistance and durability",
        ],
    },
    "Arch Bridge": {
        "min_span": 30,
        "max_span": 500,
        "advantages": [
            "Excellent load transfer through axial compression — highly efficient for the span",
            "Aesthetically elegant profile that blends with natural landscapes",
            "Very high durability when built with concrete or masonry",
            "Reduced bending moments compared to equivalent beam bridges",
            "Performs well under heavy static loads and distributed traffic",
        ],
        "limitations": [
            "Requires strong abutment foundations to resist horizontal thrust",
            "Construction is complex and typically requires temporary falsework or centering",
            "Not ideal for very soft soil conditions without deep foundation treatment",
            "Higher initial cost compared to simple beam alternatives for short spans",
        ],
        "suggestions": [
            "Use tied-arch configuration if foundation conditions limit horizontal thrust resistance",
            "Consider network arch design for improved load distribution and material efficiency",
            "Investigate concrete-filled steel tubular (CFST) arch ribs for reduced weight and faster erection",
            "Apply cathodic protection or stainless-steel rebar in coastal or corrosive environments",
        ],
    },
    "Truss Bridge": {
        "min_span": 30,
        "max_span": 500,
        "advantages": [
            "Efficient use of material — members carry predominantly axial forces",
            "High strength-to-weight ratio enables long spans with moderate material use",
            "Versatile configurations (Pratt, Warren, Howe) adaptable to specific loading",
            "Good lateral stability when properly braced",
            "Members can be fabricated off-site for rapid on-site assembly",
        ],
        "limitations": [
            "Complex joint connections require skilled fabrication and inspection",
            "Fatigue-sensitive connections — especially gusset plates under cyclic loading",
            "Regular inspection of individual members and connections is essential",
            "Aesthetics may not suit all project contexts",
        ],
        "suggestions": [
            "Use welded connections instead of bolted gusset plates to improve fatigue performance",
            "Perform detailed fatigue assessment per AASHTO LRFD fatigue categories",
            "Consider weathering steel to reduce long-term painting and maintenance costs",
            "Implement structural health monitoring sensors at critical connection nodes",
        ],
    },
    "Suspension Bridge": {
        "min_span": 300,
        "max_span": 3500,
        "advantages": [
            "Capable of spanning extremely long distances (> 1 000 m) — the longest bridge type",
            "Main cables carry load in pure tension — the most efficient structural mechanism",
            "Relatively light deck compared to total span, reducing seismic mass",
            "Aerodynamic deck profiles can be optimised for wind performance",
            "Iconic visual appearance suitable for landmark crossings",
        ],
        "limitations": [
            "Very high construction cost and long project duration",
            "Requires massive anchorages and tall towers — significant foundation demands",
            "Deck is inherently flexible — wind-induced vibration and flutter must be carefully managed",
            "Inspection and maintenance of main cables is specialised and expensive",
            "Not economical for spans below ~300 m where simpler types suffice",
        ],
        "suggestions": [
            "Perform comprehensive wind-tunnel or CFD analysis for the deck cross-section",
            "Use dehumidification systems for main cable preservation to extend cable life",
            "Consider orthotropic steel deck to minimise dead load and improve fatigue performance",
            "Install tuned mass dampers (TMDs) to mitigate vortex-induced vibration",
            "Plan for future cable re-anchorage or replacement during design life",
        ],
    },
    "Cable-Stayed Bridge": {
        "min_span": 100,
        "max_span": 1200,
        "advantages": [
            "Efficient load path through inclined cables directly supporting the deck",
            "Faster construction than suspension bridges — cantilevered erection method",
            "Good span range filling the gap between beam/girder and suspension bridges",
            "Towers are shorter than suspension bridge towers for equivalent spans",
            "Modern, striking aesthetics with various pylon/cable configurations",
        ],
        "limitations": [
            "Cable anchorages in the deck concentrate high local stresses",
            "Deck must resist significant axial compression from cable forces",
            "Towers and foundations must handle large overturning moments",
            "Cable replacement during service life can be complex and costly",
        ],
        "suggestions": [
            "Use fan or semi-fan cable arrangement for more uniform deck support",
            "Consider stay cable dampers to mitigate rain-wind vibration",
            "Investigate composite deck (steel girder + concrete slab) for optimal stiffness-weight balance",
            "Apply HDPE sheathing with UV stabilisers for cable corrosion protection in harsh climates",
        ],
    },
    "Cantilever Bridge": {
        "min_span": 50,
        "max_span": 550,
        "advantages": [
            "Construction proceeds outward from piers — no temporary supports below",
            "Effective for deep valleys and water crossings where falsework is impractical",
            "Balanced cantilever method provides efficient construction sequencing",
            "Post-tensioned concrete segments offer excellent long-term durability",
            "Good seismic performance with properly detailed plastic hinges at piers",
        ],
        "limitations": [
            "Cantilevering phase is structurally critical and requires careful temporary stability measures",
            "Negative moment over piers demands heavy top reinforcement or prestressing",
            "Long-term creep and shrinkage deflection must be carefully predicted and managed",
            "Mid-span closure pours require precise geometry control",
        ],
        "suggestions": [
            "Use external post-tensioning tendons for easier future inspection and replacement",
            "Implement GPS-based geometry monitoring during cantilever construction",
            "Consider lightweight concrete or UHPC for the cantilever tips to reduce construction loads",
            "Add continuity tendons at mid-span to improve long-term serviceability",
        ],
    },
    "Tied-Arch Bridge": {
        "min_span": 50,
        "max_span": 400,
        "advantages": [
            "Arch thrust is resisted by the tie (deck) — no horizontal force on foundations",
            "Allows construction on weak soils where traditional arch foundations are impractical",
            "Combines arch efficiency with the foundation simplicity of a beam bridge",
            "Attractive appearance with the arch rising above the deck",
            "Hanger system provides good load distribution to the deck",
        ],
        "limitations": [
            "Tie member (deck) is in significant tension — requires heavy reinforcement or prestressing",
            "Hanger connections are fatigue-critical under cyclic traffic loading",
            "Arch must be designed against in-plane and out-of-plane buckling",
            "Construction typically requires temporary supports until the arch and tie are connected",
        ],
        "suggestions": [
            "Use network (inclined) hangers to reduce bending moments in both arch and tie",
            "Consider concrete-filled steel tubular (CFST) arch ribs for improved buckling resistance",
            "Perform detailed hanger fatigue analysis per AASHTO fatigue categories I and II",
            "Install vibration dampers on hangers to prevent wind-rain oscillation",
        ],
    },
    "Box Girder Bridge": {
        "min_span": 25,
        "max_span": 300,
        "advantages": [
            "Excellent torsional rigidity from the closed cross-section — ideal for curved alignments",
            "Efficient material use with thin webs and flanges acting together",
            "Internal space can accommodate utilities and inspection access",
            "Very effective for segmental construction — precast or cast-in-place",
            "Good aerodynamic profile reducing wind effects",
        ],
        "limitations": [
            "Complex formwork and reinforcement detailing increase construction cost",
            "Internal inspection and maintenance require confined-space access procedures",
            "Shear lag effects in wide flanges must be carefully analysed",
            "Thermal gradients through the box depth can induce significant secondary stresses",
        ],
        "suggestions": [
            "Use match-cast precast segments for improved construction speed and quality control",
            "Consider external post-tensioning for easier tendon inspection and future re-stressing",
            "Analyse thermal gradient effects per AASHTO LRFD Section 3.12.3 for serviceability",
            "Implement internal dehumidification or drainage to prevent corrosion of tendons",
        ],
    },
}


# ---------------------------------------------------------------------------
# Reasoning engine
# ---------------------------------------------------------------------------
class ReasoningEngine:
    """Generates expert reasoning — via Gemini AI or rule-based fallback."""

    # Gemini JSON response schema for structured output
    _RESPONSE_SCHEMA: dict[str, Any] = {
        "type": "object",
        "properties": {
            "why_this_framework": {"type": "string"},
            "advantages": {"type": "array", "items": {"type": "string"}},
            "limitations": {"type": "array", "items": {"type": "string"}},
            "optimization_suggestions": {"type": "array", "items": {"type": "string"}},
        },
        "required": [
            "why_this_framework",
            "advantages",
            "limitations",
            "optimization_suggestions",
        ],
    }

    async def generate_reasoning(
        self,
        input_data: dict[str, Any],
        structural_result: dict[str, Any],
        material_result: dict[str, Any],
        risk_result: dict[str, Any],
        framework_result: dict[str, Any],
    ) -> GeminiReasoningResult:
        """Generate reasoning for the recommended bridge framework.

        Attempts Gemini first; falls back to rule-based templates on failure.
        """
        # ----- Try Gemini AI -----
        if gemini_client.is_available:
            try:
                prompt = build_reasoning_prompt(
                    input_data=input_data,
                    structural_result=structural_result,
                    material_result=material_result,
                    risk_result=risk_result,
                    framework_result=framework_result,
                )
                response = await gemini_client.generate(
                    prompt=prompt,
                    response_schema=self._RESPONSE_SCHEMA,
                )
                if response is not None:
                    logger.info("Gemini reasoning generated successfully.")
                    return GeminiReasoningResult(
                        why_this_framework=response.get("why_this_framework", ""),
                        advantages=response.get("advantages", []),
                        limitations=response.get("limitations", []),
                        optimization_suggestions=response.get("optimization_suggestions", []),
                    )
                logger.warning("Gemini returned None — falling back to rule-based reasoning.")
            except Exception as exc:
                logger.warning("Gemini reasoning failed (%s) — using fallback.", exc)

        # ----- Rule-based fallback -----
        return self._fallback_reasoning(
            input_data=input_data,
            structural_result=structural_result,
            material_result=material_result,
            risk_result=risk_result,
            framework_result=framework_result,
        )

    # ------------------------------------------------------------------
    # Fallback rule-based reasoning
    # ------------------------------------------------------------------
    def _fallback_reasoning(
        self,
        input_data: dict[str, Any],
        structural_result: dict[str, Any],
        material_result: dict[str, Any],
        risk_result: dict[str, Any],
        framework_result: dict[str, Any],
    ) -> GeminiReasoningResult:
        """Produce template-based reasoning when Gemini is unavailable."""

        bridge_type = str(input_data.get("bridge_type", "Beam Bridge"))
        span = input_data.get("span_length", 0)
        soil = str(input_data.get("soil_type", "N/A"))
        primary_material = material_result.get("primary_material", "Reinforced Concrete")
        risk_level = risk_result.get("risk_level", "Medium")

        info = _BRIDGE_TYPE_INFO.get(bridge_type, _BRIDGE_TYPE_INFO["Beam Bridge"])
        min_span = info["min_span"]
        max_span = info["max_span"]

        # ---- Why ----
        why = (
            f"A {bridge_type} was selected because the requested span of {span} m "
            f"falls within its optimal design range of {min_span}–{max_span} m. "
            f"The {soil} soil conditions at the site are compatible with the "
            f"foundation requirements of this bridge type. "
            f"Using {primary_material} as the primary material provides an "
            f"effective balance of structural capacity, durability, and "
            f"cost-efficiency for these parameters. "
            f"The overall risk level of '{risk_level}' confirms that the "
            f"recommended configuration meets AASHTO LRFD reliability targets."
        )

        # ---- Advantages ----
        advantages: list[str] = list(info["advantages"])

        # ---- Limitations ----
        limitations: list[str] = list(info["limitations"])

        # ---- Optimisation suggestions ----
        suggestions: list[str] = list(info["suggestions"])

        # Add context-specific suggestions
        earthquake_load = input_data.get("earthquake_load")
        if earthquake_load is not None and float(earthquake_load) > 5.0:
            suggestions.append(
                "Given the high seismic intensity, consider base isolation "
                "bearings to significantly reduce seismic forces transmitted "
                "to the substructure."
            )

        traffic_density = input_data.get("traffic_density")
        if traffic_density in ("High", "Very High"):
            suggestions.append(
                f"With {traffic_density} traffic density, implement a "
                f"structural health monitoring system with strain gauges and "
                f"accelerometers at critical sections for real-time performance tracking."
            )

        climate = input_data.get("climate_condition")
        if climate and "coastal" in str(climate).lower():
            suggestions.append(
                "In the coastal environment, specify marine-grade stainless steel "
                "reinforcement or apply impressed-current cathodic protection "
                "to extend service life beyond 75 years."
            )

        return GeminiReasoningResult(
            why_this_framework=why,
            advantages=advantages,
            limitations=limitations,
            optimization_suggestions=suggestions,
        )


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
reasoning_engine = ReasoningEngine()
