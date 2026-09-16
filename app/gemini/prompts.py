"""
Gemini Prompt Templates — Structured prompts for the reasoning layer.

Gemini does NOT calculate anything.  It receives pre-computed engineering
results and generates human-readable explanations and optimisation advice.
"""

from __future__ import annotations

from typing import Any


# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT: str = """\
You are a senior structural engineering expert with 30+ years of experience \
in bridge design, AASHTO LRFD Bridge Design Specifications, and modern \
construction methods.

YOUR ROLE:
• You EXPLAIN engineering decisions — you do NOT perform calculations.
• You receive pre-computed structural analysis results, material scores, \
  risk assessments, and framework recommendations produced by a validated \
  local analysis engine.
• Your job is to provide clear, technically accurate reasoning about WHY \
  the recommended framework was chosen, what its advantages and limitations \
  are, and what optimisations the engineer should consider.

RULES:
1. Never invent numerical values.  Refer only to the data provided.
2. Use standard civil-engineering terminology.
3. Keep language professional but accessible to a graduate-level engineer.
4. Structure your response as JSON matching the requested schema exactly.
"""


# ---------------------------------------------------------------------------
# Prompt builder
# ---------------------------------------------------------------------------
def build_reasoning_prompt(
    input_data: dict[str, Any],
    structural_result: dict[str, Any],
    material_result: dict[str, Any],
    risk_result: dict[str, Any],
    framework_result: dict[str, Any],
) -> str:
    """Assemble a detailed prompt for the Gemini reasoning layer.

    Parameters
    ----------
    input_data:
        Original bridge analysis request parameters.
    structural_result:
        Pre-computed structural analysis (loads, deflection, etc.).
    material_result:
        Material recommendation with scores.
    risk_result:
        Risk assessment output (failure probability, critical points).
    framework_result:
        Recommended framework configuration (deck, piers, foundation …).

    Returns
    -------
    str
        The full prompt string (system + context + instruction).
    """

    # ------------------------------------------------------------------
    # 1.  Bridge parameters summary
    # ------------------------------------------------------------------
    params_section = _format_section(
        "BRIDGE PARAMETERS (user input)",
        {
            "Bridge Type": input_data.get("bridge_type", "N/A"),
            "Span Length (m)": input_data.get("span_length", "N/A"),
            "Width (m)": input_data.get("width", "N/A"),
            "Height / Clearance (m)": input_data.get("height", "N/A"),
            "Soil Type": input_data.get("soil_type", "N/A"),
            "Dead Load (kN)": input_data.get("dead_load", "not specified"),
            "Live Load (kN)": input_data.get("live_load", "not specified"),
            "Wind Load (kN/m²)": input_data.get("wind_load", "not specified"),
            "Earthquake Intensity (0-10)": input_data.get("earthquake_load", "not specified"),
            "Traffic Density": input_data.get("traffic_density", "not specified"),
            "Climate Condition": input_data.get("climate_condition", "not specified"),
            "Construction Budget": input_data.get("construction_budget", "not specified"),
            "Expected Lifespan (years)": input_data.get("expected_lifespan", "not specified"),
        },
    )

    # ------------------------------------------------------------------
    # 2.  Pre-computed structural analysis
    # ------------------------------------------------------------------
    structural_section = _format_section(
        "STRUCTURAL ANALYSIS RESULTS (pre-computed locally — do NOT recalculate)",
        structural_result,
    )

    # ------------------------------------------------------------------
    # 3.  Material recommendation
    # ------------------------------------------------------------------
    material_section = _format_section(
        "MATERIAL RECOMMENDATION (locally scored)",
        material_result,
    )

    # ------------------------------------------------------------------
    # 4.  Risk assessment
    # ------------------------------------------------------------------
    risk_section = _format_section(
        "RISK ASSESSMENT (locally computed)",
        risk_result,
    )

    # ------------------------------------------------------------------
    # 5.  Framework recommendation
    # ------------------------------------------------------------------
    framework_section = _format_section(
        "RECOMMENDED FRAMEWORK CONFIGURATION",
        framework_result,
    )

    # ------------------------------------------------------------------
    # 6.  Instruction to Gemini
    # ------------------------------------------------------------------
    instruction = """\
Based on ALL of the above pre-computed results, provide your expert reasoning:

1. **why_this_framework** — A 3-5 sentence explanation of why this specific \
   framework configuration (deck structure, foundation, support system, pier \
   design, reinforcement pattern) is the best choice for the given parameters. \
   Reference specific numbers from the structural analysis.

2. **advantages** — A list of 4-6 specific advantages of this recommendation. \
   Tie each advantage back to a specific input parameter or analysis result.

3. **limitations** — A list of 3-5 honest limitations or trade-offs that the \
   engineer should be aware of.

4. **optimization_suggestions** — A list of 3-5 actionable optimisation \
   suggestions that could improve performance, reduce cost, or extend lifespan. \
   Be specific (e.g., "Consider post-tensioned tendons to reduce deflection \
   by approximately 15-20%").

Return your response as a JSON object with exactly these four keys.
"""

    # Combine everything
    full_prompt = "\n\n".join([
        SYSTEM_PROMPT,
        params_section,
        structural_section,
        material_section,
        risk_section,
        framework_section,
        instruction,
    ])

    return full_prompt


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
def _format_section(title: str, data: dict[str, Any]) -> str:
    """Format a key-value dict into a readable prompt section."""
    lines: list[str] = [f"--- {title} ---"]
    for key, value in data.items():
        lines.append(f"  • {key}: {value}")
    return "\n".join(lines)
