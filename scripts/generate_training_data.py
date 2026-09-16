"""
Synthetic Training Data Generator for Bridge Engineering Recommendation System.

Generates 10,000 bridge records with physically-consistent parameters and
engineering-formula-based target labels. Output is saved as CSV for ML training.

Usage:
    python scripts/generate_training_data.py
    python scripts/generate_training_data.py --num-records 5000 --output data/bridges.csv
"""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

BRIDGE_TYPES: list[str] = [
    "Beam Bridge",
    "Arch Bridge",
    "Truss Bridge",
    "Suspension Bridge",
    "Cable-Stayed Bridge",
    "Cantilever Bridge",
    "Tied-Arch Bridge",
    "Box Girder Bridge",
]

BRIDGE_TYPE_WEIGHTS: list[float] = [0.25, 0.12, 0.12, 0.08, 0.10, 0.10, 0.08, 0.15]

# Span ranges (metres) per bridge type — engineering-reasonable bounds
SPAN_RANGES: dict[str, tuple[float, float]] = {
    "Beam Bridge": (6.0, 60.0),
    "Arch Bridge": (30.0, 300.0),
    "Truss Bridge": (20.0, 200.0),
    "Suspension Bridge": (200.0, 2500.0),
    "Cable-Stayed Bridge": (100.0, 1100.0),
    "Cantilever Bridge": (50.0, 550.0),
    "Tied-Arch Bridge": (50.0, 400.0),
    "Box Girder Bridge": (25.0, 250.0),
}

# Typical span-to-depth ratios for estimating structural depth
SPAN_DEPTH_RATIOS: dict[str, tuple[float, float]] = {
    "Beam Bridge": (12.0, 20.0),
    "Arch Bridge": (20.0, 40.0),
    "Truss Bridge": (8.0, 15.0),
    "Suspension Bridge": (50.0, 100.0),
    "Cable-Stayed Bridge": (30.0, 60.0),
    "Cantilever Bridge": (15.0, 25.0),
    "Tied-Arch Bridge": (15.0, 30.0),
    "Box Girder Bridge": (15.0, 25.0),
}

SOIL_TYPES: list[str] = [
    "Rock",
    "Dense Sand",
    "Loose Sand",
    "Stiff Clay",
    "Soft Clay",
    "Alluvial",
]

# Soil bearing-capacity factor (kPa, approximate) — used for safety calcs
SOIL_BEARING: dict[str, float] = {
    "Rock": 3000.0,
    "Dense Sand": 600.0,
    "Loose Sand": 200.0,
    "Stiff Clay": 400.0,
    "Soft Clay": 100.0,
    "Alluvial": 150.0,
}

# Compatible soils per bridge type (heavier bridges need better soil)
COMPATIBLE_SOILS: dict[str, list[str]] = {
    "Beam Bridge": SOIL_TYPES,
    "Arch Bridge": ["Rock", "Dense Sand", "Stiff Clay"],
    "Truss Bridge": ["Rock", "Dense Sand", "Stiff Clay", "Loose Sand"],
    "Suspension Bridge": ["Rock", "Dense Sand"],
    "Cable-Stayed Bridge": ["Rock", "Dense Sand", "Stiff Clay"],
    "Cantilever Bridge": ["Rock", "Dense Sand", "Stiff Clay"],
    "Tied-Arch Bridge": ["Rock", "Dense Sand", "Stiff Clay", "Alluvial"],
    "Box Girder Bridge": ["Rock", "Dense Sand", "Stiff Clay", "Loose Sand"],
}

TRAFFIC_DENSITIES: list[str] = ["Low", "Medium", "High", "Very High"]
TRAFFIC_ORDINAL: dict[str, int] = {"Low": 0, "Medium": 1, "High": 2, "Very High": 3}

DRAINAGE_REQUIREMENTS: list[str] = ["Basic", "Standard", "Advanced"]

CLIMATE_CONDITIONS: list[str] = [
    "Arid",
    "Temperate",
    "Tropical",
    "Coastal Humid",
    "Cold/Arctic",
    "Monsoon",
    "Seismic Zone",
]

# Climate severity multiplier for durability calculations
CLIMATE_SEVERITY: dict[str, float] = {
    "Arid": 0.8,
    "Temperate": 1.0,
    "Tropical": 1.2,
    "Coastal Humid": 1.5,
    "Cold/Arctic": 1.3,
    "Monsoon": 1.4,
    "Seismic Zone": 1.6,
}

WATER_CURRENT_LEVELS: list[str] = ["None", "Low", "Moderate", "High"]

MATERIAL_NAMES: list[str] = [
    "Reinforced Concrete",
    "Prestressed Concrete",
    "Structural Steel",
    "Composite Materials",
    "Fiber Reinforced Polymer (FRP)",
]

# ---------------------------------------------------------------------------
# Material database loader
# ---------------------------------------------------------------------------

def _load_material_properties() -> dict[str, dict[str, Any]]:
    """Load material properties from JSON, with inline fallback."""
    json_path = Path(__file__).resolve().parent.parent / "data" / "material_properties.json"
    if json_path.exists():
        with open(json_path, "r", encoding="utf-8") as f:
            return json.load(f)
    # Inline fallback so script is self-contained
    return {
        "Reinforced Concrete": {
            "density_kg_m3": 2500, "fatigue_resistance": 6,
            "corrosion_resistance": 5, "base_lifespan_years": 50,
            "suitable_bridge_types": ["Beam Bridge", "Arch Bridge", "Cantilever Bridge", "Box Girder Bridge"],
        },
        "Prestressed Concrete": {
            "density_kg_m3": 2500, "fatigue_resistance": 7,
            "corrosion_resistance": 6, "base_lifespan_years": 75,
            "suitable_bridge_types": ["Beam Bridge", "Arch Bridge", "Cable-Stayed Bridge", "Cantilever Bridge", "Box Girder Bridge"],
        },
        "Structural Steel": {
            "density_kg_m3": 7850, "fatigue_resistance": 8,
            "corrosion_resistance": 3, "base_lifespan_years": 100,
            "suitable_bridge_types": BRIDGE_TYPES,
        },
        "Composite Materials": {
            "density_kg_m3": 2200, "fatigue_resistance": 9,
            "corrosion_resistance": 8, "base_lifespan_years": 80,
            "suitable_bridge_types": ["Truss Bridge", "Suspension Bridge", "Cable-Stayed Bridge", "Tied-Arch Bridge"],
        },
        "Fiber Reinforced Polymer (FRP)": {
            "density_kg_m3": 1800, "fatigue_resistance": 9,
            "corrosion_resistance": 10, "base_lifespan_years": 60,
            "suitable_bridge_types": ["Beam Bridge", "Cable-Stayed Bridge"],
        },
    }


# ---------------------------------------------------------------------------
# Target label computation (engineering heuristics)
# ---------------------------------------------------------------------------

def _compute_safety_score(
    span: float,
    dead_load: float,
    live_load: float,
    wind_load: float,
    earthquake_load: float,
    soil_type: str,
    bridge_type: str,
    fatigue_life_req: float,
) -> float:
    """
    Compute a 0-100 safety score using AASHTO-inspired load factors.

    Higher is safer. Penalises high load/span ratios, poor soil, and
    seismic/wind exposure.
    """
    total_load = dead_load + live_load
    # AASHTO LRFD-inspired demand/capacity ratio (simplified)
    load_intensity = total_load / max(span * 10.0, 1.0)  # kN/m proxy
    soil_factor = SOIL_BEARING.get(soil_type, 200.0) / 3000.0  # 0-1

    # Wind + seismic penalty (normalised)
    env_penalty = (wind_load / 500.0) * 0.4 + (earthquake_load / 10.0) * 0.6

    # Base score from inverse of demand ratio, clamped
    base = 100.0 - (load_intensity / 50.0) * 30.0
    base += soil_factor * 15.0
    base -= env_penalty * 20.0

    # Fatigue bonus: longer requirement ⇒ need more robust design ⇒ lower raw score
    base -= max(0.0, (fatigue_life_req - 75.0)) * 0.1

    # Span-type appropriateness penalty
    span_min, span_max = SPAN_RANGES[bridge_type]
    span_mid = (span_min + span_max) / 2.0
    deviation = abs(span - span_mid) / (span_max - span_min + 1.0)
    base -= deviation * 10.0

    return float(np.clip(base, 0.0, 100.0))


def _compute_optimal_framework(
    span: float,
    total_load: float,
    earthquake_load: float,
    wind_load: float,
) -> int:
    """
    Heuristic to pick the best bridge-type index (0-7) given loading.

    Uses span length as primary driver with load adjustments.
    """
    scores = np.zeros(len(BRIDGE_TYPES))
    for i, bt in enumerate(BRIDGE_TYPES):
        s_min, s_max = SPAN_RANGES[bt]
        # Span suitability — Gaussian-like score centred on the range
        mid = (s_min + s_max) / 2.0
        sigma = (s_max - s_min) / 2.5
        scores[i] = np.exp(-0.5 * ((span - mid) / max(sigma, 1.0)) ** 2) * 100.0
        # Heavy-load bonus for steel-friendly types
        if total_load > 8000.0 and bt in ("Truss Bridge", "Suspension Bridge", "Cable-Stayed Bridge"):
            scores[i] += 10.0
        # Seismic penalty for rigid types
        if earthquake_load > 6.0 and bt in ("Arch Bridge", "Box Girder Bridge"):
            scores[i] -= 15.0
        # Wind bonus for aerodynamic types
        if wind_load > 300.0 and bt in ("Cable-Stayed Bridge", "Suspension Bridge"):
            scores[i] += 8.0
    return int(np.argmax(scores))


def _compute_durability_class(
    climate: str,
    corrosion_res: float,
    fatigue_res: float,
    fatigue_life_req: float,
    base_lifespan: float,
) -> int:
    """Durability class: 0=Poor, 1=Fair, 2=Good, 3=Excellent."""
    severity = CLIMATE_SEVERITY.get(climate, 1.0)
    effective_life = base_lifespan * (corrosion_res / 10.0) * (fatigue_res / 10.0) / severity
    ratio = effective_life / max(fatigue_life_req, 1.0)
    if ratio >= 1.5:
        return 3  # Excellent
    elif ratio >= 1.0:
        return 2  # Good
    elif ratio >= 0.7:
        return 1  # Fair
    return 0  # Poor


def _compute_risk_level(
    safety_score: float,
    earthquake_load: float,
    wind_load: float,
    soil_type: str,
) -> int:
    """Risk level: 0=Low, 1=Medium, 2=High, 3=Critical."""
    risk = 0.0
    risk += (100.0 - safety_score) * 0.4
    risk += earthquake_load * 3.0
    risk += (wind_load / 500.0) * 15.0
    if soil_type in ("Soft Clay", "Alluvial", "Loose Sand"):
        risk += 10.0
    if risk > 60.0:
        return 3
    elif risk > 40.0:
        return 2
    elif risk > 20.0:
        return 1
    return 0


def _compute_recommended_material(
    bridge_type: str,
    span: float,
    climate: str,
    materials: dict[str, dict[str, Any]],
) -> int:
    """Pick best material index (0-4) from suitability + environment."""
    best_idx = 0
    best_score = -1e9
    for idx, (mat_name, props) in enumerate(materials.items()):
        if bridge_type not in props.get("suitable_bridge_types", []):
            continue
        score = 0.0
        # Corrosion resistance matters more in harsh climates
        severity = CLIMATE_SEVERITY.get(climate, 1.0)
        score += props.get("corrosion_resistance", 5) * severity * 2.0
        score += props.get("fatigue_resistance", 5) * 1.5
        # Favour lighter materials for long spans
        density = props.get("density_kg_m3", 2500)
        score -= (density / 10000.0) * span * 0.01
        # Cost penalty
        score -= props.get("cost_index", 5) * 1.0
        if score > best_score:
            best_score = score
            best_idx = idx
    return best_idx


def _compute_durability_index(
    climate: str,
    corrosion_res: float,
    fatigue_res: float,
    drainage: str,
    water_current: str,
) -> float:
    """Compute a 0-100 durability index."""
    severity = CLIMATE_SEVERITY.get(climate, 1.0)
    base = (corrosion_res + fatigue_res) / 20.0 * 100.0  # 0-100
    base /= severity
    # Drainage bonus
    drainage_bonus = {"Basic": 0, "Standard": 5, "Advanced": 10}
    base += drainage_bonus.get(drainage, 0)
    # Water current penalty
    water_penalty = {"None": 0, "Low": 3, "Moderate": 8, "High": 15}
    base -= water_penalty.get(water_current, 0)
    return float(np.clip(base, 0.0, 100.0))


# ---------------------------------------------------------------------------
# Record generation
# ---------------------------------------------------------------------------

def generate_single_record(
    rng: np.random.Generator,
    materials: dict[str, dict[str, Any]],
) -> dict[str, Any]:
    """Generate one bridge record with all features and target labels."""

    # --- Bridge type (weighted sampling) ---
    bridge_type: str = rng.choice(BRIDGE_TYPES, p=BRIDGE_TYPE_WEIGHTS)  # type: ignore[arg-type]
    bt_idx = BRIDGE_TYPES.index(bridge_type)

    # --- Span ---
    s_min, s_max = SPAN_RANGES[bridge_type]
    span_length = float(rng.uniform(s_min, s_max))

    # --- Width (6-50 m) — wider for highway-class ---
    traffic_density: str = rng.choice(TRAFFIC_DENSITIES)  # type: ignore[arg-type]
    width_base = {"Low": (6.0, 12.0), "Medium": (10.0, 20.0),
                  "High": (16.0, 35.0), "Very High": (25.0, 50.0)}
    w_lo, w_hi = width_base[traffic_density]
    width = float(rng.uniform(w_lo, w_hi))

    low_height = max(5.0, span_length * 0.05)
    high_height = max(low_height + 2.0, min(120.0, span_length * 0.25))
    height = float(rng.uniform(low_height, high_height))

    # --- Soil ---
    soil_type: str = rng.choice(COMPATIBLE_SOILS[bridge_type])  # type: ignore[arg-type]

    # --- Structural depth & dead load ---
    sd_lo, sd_hi = SPAN_DEPTH_RATIOS[bridge_type]
    span_depth_ratio = float(rng.uniform(sd_lo, sd_hi))
    depth = span_length / span_depth_ratio
    # Pick a plausible material for density estimation
    candidate_mats = [m for m, p in materials.items() if bridge_type in p.get("suitable_bridge_types", [])]
    chosen_mat = rng.choice(candidate_mats) if candidate_mats else "Reinforced Concrete"  # type: ignore[arg-type]
    density = materials[chosen_mat]["density_kg_m3"]
    deck_area = span_length * width
    dead_load = float(density * deck_area * depth * 9.81 / 1000.0)  # kN

    # --- Live load (traffic-based) ---
    ll_ranges = {"Low": (500, 3000), "Medium": (2000, 7000),
                 "High": (5000, 12000), "Very High": (8000, 15000)}
    ll_lo, ll_hi = ll_ranges[traffic_density]
    live_load = float(rng.uniform(ll_lo, ll_hi))

    # --- Environmental loads ---
    climate_condition: str = rng.choice(CLIMATE_CONDITIONS)  # type: ignore[arg-type]
    wind_base = {"Arid": (50, 200), "Temperate": (80, 300), "Tropical": (100, 400),
                 "Coastal Humid": (150, 500), "Cold/Arctic": (100, 350),
                 "Monsoon": (120, 450), "Seismic Zone": (80, 300)}
    w_range = wind_base.get(climate_condition, (50, 500))
    wind_load = float(rng.uniform(*w_range))

    eq_base = {"Seismic Zone": (4.0, 10.0)}
    eq_lo, eq_hi = eq_base.get(climate_condition, (0.0, 5.0))
    earthquake_load = float(rng.uniform(eq_lo, eq_hi))

    thermal_expansion = float(rng.uniform(10.0, 60.0))  # °C range

    fatigue_life_requirement = float(rng.uniform(25.0, 150.0))

    drainage_requirement: str = rng.choice(DRAINAGE_REQUIREMENTS)  # type: ignore[arg-type]

    # --- Aerodynamic stability (span-driven) ---
    if span_length > 500.0:
        aerodynamic_stability = "High"
    elif span_length > 150.0:
        aerodynamic_stability = "Medium"
    else:
        aerodynamic_stability = "Low"

    # --- Vibration analysis ---
    vibration_analysis = "Required" if (span_length > 200.0 or traffic_density in ("High", "Very High")) else "Not Required"

    # --- Water current ---
    water_current_impact: str = rng.choice(WATER_CURRENT_LEVELS)  # type: ignore[arg-type]

    # --- Material properties for label computation ---
    mat_props = materials[chosen_mat]
    corrosion_res = mat_props.get("corrosion_resistance", 5)
    fatigue_res = mat_props.get("fatigue_resistance", 5)
    base_lifespan = mat_props.get("base_lifespan_years", 50)

    # --- Derived: durability index ---
    durability_index = _compute_durability_index(
        climate_condition, corrosion_res, fatigue_res,
        drainage_requirement, water_current_impact,
    )

    # ----- TARGET LABELS -----
    total_load = dead_load + live_load

    safety_score = _compute_safety_score(
        span_length, dead_load, live_load, wind_load, earthquake_load,
        soil_type, bridge_type, fatigue_life_requirement,
    )

    optimal_framework_class = _compute_optimal_framework(
        span_length, total_load, earthquake_load, wind_load,
    )

    durability_class = _compute_durability_class(
        climate_condition, corrosion_res, fatigue_res,
        fatigue_life_requirement, base_lifespan,
    )

    risk_level = _compute_risk_level(
        safety_score, earthquake_load, wind_load, soil_type,
    )

    recommended_material_idx = _compute_recommended_material(
        bridge_type, span_length, climate_condition, materials,
    )

    return {
        # --- Features ---
        "bridge_type": bridge_type,
        "span_length": round(span_length, 2),
        "width": round(width, 2),
        "height": round(height, 2),
        "soil_type": soil_type,
        "dead_load": round(dead_load, 2),
        "live_load": round(live_load, 2),
        "wind_load": round(wind_load, 2),
        "earthquake_load": round(earthquake_load, 2),
        "thermal_expansion": round(thermal_expansion, 2),
        "fatigue_life_requirement": round(fatigue_life_requirement, 2),
        "traffic_density": traffic_density,
        "drainage_requirement": drainage_requirement,
        "climate_condition": climate_condition,
        "aerodynamic_stability": aerodynamic_stability,
        "vibration_analysis": vibration_analysis,
        "water_current_impact": water_current_impact,
        "durability_index": round(durability_index, 2),
        # --- Targets ---
        "safety_score": round(safety_score, 2),
        "optimal_framework_class": optimal_framework_class,
        "durability_class": durability_class,
        "risk_level": risk_level,
        "recommended_material_idx": recommended_material_idx,
    }


# ---------------------------------------------------------------------------
# Main generator
# ---------------------------------------------------------------------------

def generate_dataset(
    num_records: int = 10_000,
    seed: int = 42,
) -> pd.DataFrame:
    """Generate *num_records* synthetic bridge engineering records."""
    rng = np.random.default_rng(seed)
    materials = _load_material_properties()

    records: list[dict[str, Any]] = []
    milestone = max(1, num_records // 10)

    print(f"Generating {num_records:,} bridge records...")
    for i in range(num_records):
        records.append(generate_single_record(rng, materials))
        if (i + 1) % milestone == 0:
            print(f"  [{i + 1:>6,} / {num_records:,}] records generated")

    df = pd.DataFrame(records)
    print(f"Dataset shape: {df.shape}")
    return df


def print_summary(df: pd.DataFrame) -> None:
    """Print summary statistics for the generated dataset."""
    sep = "=" * 60
    print(f"\n{sep}")
    print("  TRAINING DATA SUMMARY")
    print(sep)

    print(f"\nTotal records : {len(df):,}")
    print(f"Total columns : {df.shape[1]}")

    print("\n--- Bridge Type Distribution ---")
    bt_counts = df["bridge_type"].value_counts()
    for bt, cnt in bt_counts.items():
        print(f"  {bt:<25s} {cnt:>5,}  ({cnt / len(df) * 100:5.1f}%)")

    print("\n--- Numeric Feature Ranges ---")
    numeric_cols = [
        "span_length", "width", "height", "dead_load", "live_load",
        "wind_load", "earthquake_load", "thermal_expansion",
        "fatigue_life_requirement", "durability_index",
    ]
    for col in numeric_cols:
        print(f"  {col:<28s}  min={df[col].min():>12.2f}  max={df[col].max():>12.2f}  mean={df[col].mean():>12.2f}")

    print("\n--- Target Label Distribution ---")
    print(f"  safety_score         : mean={df['safety_score'].mean():.2f}  std={df['safety_score'].std():.2f}")
    print(f"  optimal_framework    : {df['optimal_framework_class'].value_counts().to_dict()}")
    print(f"  durability_class     : {df['durability_class'].value_counts().to_dict()}")
    print(f"  risk_level           : {df['risk_level'].value_counts().to_dict()}")
    print(f"  recommended_material : {df['recommended_material_idx'].value_counts().to_dict()}")

    print(f"\n{sep}\n")


# ---------------------------------------------------------------------------
# CLI entry-point
# ---------------------------------------------------------------------------

def main() -> None:
    parser = argparse.ArgumentParser(
        description="Generate synthetic bridge engineering training data.",
    )
    parser.add_argument(
        "--num-records", "-n", type=int, default=10_000,
        help="Number of records to generate (default: 10 000).",
    )
    parser.add_argument(
        "--output", "-o", type=str, default="data/historical_bridges.csv",
        help="Output CSV path (default: data/historical_bridges.csv).",
    )
    parser.add_argument(
        "--seed", "-s", type=int, default=42,
        help="Random seed for reproducibility (default: 42).",
    )
    args = parser.parse_args()

    df = generate_dataset(num_records=args.num_records, seed=args.seed)
    print_summary(df)

    out_path = Path(args.output)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)
    print(f"[SUCCESS] Saved {len(df):,} records -> {out_path.resolve()}")


if __name__ == "__main__":
    main()
