"""
Feature Engineering for Bridge Engineering ML Pipeline.

Handles categorical encoding, numeric standardisation, derived feature
computation, and scaler persistence for both batch training and single-record
inference.
"""

from __future__ import annotations

import logging
from pathlib import Path
from typing import Any

import joblib
import numpy as np
import pandas as pd
from sklearn.preprocessing import StandardScaler

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Category definitions (must match generate_training_data.py)
# ---------------------------------------------------------------------------

BRIDGE_TYPES: list[str] = [
    "Beam Bridge", "Arch Bridge", "Truss Bridge", "Suspension Bridge",
    "Cable-Stayed Bridge", "Cantilever Bridge", "Tied-Arch Bridge", "Box Girder Bridge",
]

SOIL_TYPES: list[str] = [
    "Rock", "Dense Sand", "Loose Sand", "Stiff Clay", "Soft Clay", "Alluvial",
]

CLIMATE_CONDITIONS: list[str] = [
    "Arid", "Temperate", "Tropical", "Coastal Humid",
    "Cold/Arctic", "Monsoon", "Seismic Zone",
]

# Ordinal mappings (increasing severity / capacity)
TRAFFIC_DENSITY_MAP: dict[str, int] = {"Low": 0, "Medium": 1, "High": 2, "Very High": 3}
DRAINAGE_MAP: dict[str, int] = {"Basic": 0, "Standard": 1, "Advanced": 2}
AERODYNAMIC_MAP: dict[str, int] = {"Low": 0, "Medium": 1, "High": 2}
WATER_CURRENT_MAP: dict[str, int] = {"None": 0, "Low": 1, "Moderate": 2, "High": 3}

# Numeric features that get standardised
NUMERIC_FEATURES: list[str] = [
    "span_length", "width", "height",
    "dead_load", "live_load", "wind_load",
    "earthquake_load", "thermal_expansion",
    "fatigue_life_requirement", "durability_index",
]

# Derived features (computed before scaling)
DERIVED_FEATURES: list[str] = [
    "span_to_width_ratio",
    "span_to_height_ratio",
    "total_load",
    "load_intensity",
    "seismic_wind_index",
]


class FeatureEngineer:
    """
    End-to-end feature extraction & preprocessing pipeline.

    Workflow
    -------
    Training:
        fe = FeatureEngineer()
        X = fe.fit_transform(train_df)
        fe.save_scaler("path/to/scaler.joblib")

    Inference:
        fe = FeatureEngineer()
        fe.load_scaler("path/to/scaler.joblib")
        X = fe.transform(input_dict)
    """

    def __init__(self) -> None:
        self._scaler: StandardScaler | None = None
        self._fitted: bool = False
        self._feature_names: list[str] = []

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def fit_transform(self, df: pd.DataFrame) -> np.ndarray:
        """Fit the scaler on *df* and return the feature matrix.

        Parameters
        ----------
        df : pd.DataFrame
            Raw training dataframe with all feature columns.

        Returns
        -------
        np.ndarray
            2-D feature matrix of shape ``(n_samples, n_features)``.
        """
        enriched = self._add_derived_features(df.copy())
        numeric_part = enriched[NUMERIC_FEATURES + DERIVED_FEATURES].values.astype(np.float64)

        self._scaler = StandardScaler()
        numeric_scaled = self._scaler.fit_transform(numeric_part)
        self._fitted = True

        categorical_part = self._encode_categoricals(enriched)
        X = np.hstack([numeric_scaled, categorical_part])

        self._feature_names = self._build_feature_names()
        logger.info("FeatureEngineer fitted — %d features extracted.", X.shape[1])
        return X

    def transform(self, input_data: dict[str, Any] | pd.DataFrame) -> np.ndarray:
        """Transform a single record (dict) or a DataFrame for inference.

        Parameters
        ----------
        input_data : dict | pd.DataFrame
            Either a single-record dict or a batch DataFrame.

        Returns
        -------
        np.ndarray
            Feature matrix ready for model inference.

        Raises
        ------
        RuntimeError
            If the scaler has not been fitted or loaded yet.
        """
        if self._scaler is None or not self._fitted:
            raise RuntimeError(
                "Scaler is not fitted. Call fit_transform() or load_scaler() first."
            )

        if isinstance(input_data, dict):
            df = pd.DataFrame([input_data])
        else:
            df = input_data.copy()

        enriched = self._add_derived_features(df)
        numeric_part = enriched[NUMERIC_FEATURES + DERIVED_FEATURES].values.astype(np.float64)
        numeric_scaled = self._scaler.transform(numeric_part)

        categorical_part = self._encode_categoricals(enriched)
        return np.hstack([numeric_scaled, categorical_part])

    def save_scaler(self, path: str | Path) -> None:
        """Persist the fitted scaler + metadata to disk."""
        if self._scaler is None:
            raise RuntimeError("No scaler to save — call fit_transform() first.")
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        payload = {
            "scaler": self._scaler,
            "feature_names": self._feature_names,
        }
        joblib.dump(payload, path)
        logger.info("Scaler saved → %s", path)

    def load_scaler(self, path: str | Path) -> None:
        """Load a previously-saved scaler from disk."""
        path = Path(path)
        if not path.exists():
            raise FileNotFoundError(f"Scaler file not found: {path}")
        payload = joblib.load(path)
        self._scaler = payload["scaler"]
        self._feature_names = payload.get("feature_names", [])
        self._fitted = True
        logger.info("Scaler loaded ← %s  (%d features)", path, len(self._feature_names))

    @property
    def feature_names(self) -> list[str]:
        """Return ordered list of feature names after encoding."""
        return list(self._feature_names)

    @property
    def n_features(self) -> int:
        """Total number of features produced by the pipeline."""
        return len(self._feature_names)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    @staticmethod
    def _add_derived_features(df: pd.DataFrame) -> pd.DataFrame:
        """Compute derived engineering features."""
        df["span_to_width_ratio"] = df["span_length"] / df["width"].clip(lower=1.0)
        df["span_to_height_ratio"] = df["span_length"] / df["height"].clip(lower=1.0)
        df["total_load"] = df["dead_load"] + df["live_load"]
        deck_area = df["span_length"] * df["width"]
        df["load_intensity"] = df["total_load"] / deck_area.clip(lower=1.0)
        df["seismic_wind_index"] = (
            df["earthquake_load"] * df["wind_load"] / 100.0
        )
        return df

    @staticmethod
    def _encode_categoricals(df: pd.DataFrame) -> np.ndarray:
        """One-hot / ordinal encode all categorical columns.

        Returns a 2-D numpy array with deterministic column order.
        """
        parts: list[np.ndarray] = []

        # --- One-hot: bridge_type (8 cols) ---
        for bt in BRIDGE_TYPES:
            parts.append((df["bridge_type"] == bt).values.astype(np.float64).reshape(-1, 1))

        # --- One-hot: soil_type (6 cols) ---
        for st in SOIL_TYPES:
            parts.append((df["soil_type"] == st).values.astype(np.float64).reshape(-1, 1))

        # --- One-hot: climate_condition (7 cols) ---
        for cc in CLIMATE_CONDITIONS:
            parts.append((df["climate_condition"] == cc).values.astype(np.float64).reshape(-1, 1))

        # --- Ordinal: traffic_density (1 col) ---
        parts.append(
            df["traffic_density"].map(TRAFFIC_DENSITY_MAP).fillna(0).values.astype(np.float64).reshape(-1, 1)
        )

        # --- Ordinal: drainage_requirement (1 col) ---
        parts.append(
            df["drainage_requirement"].map(DRAINAGE_MAP).fillna(0).values.astype(np.float64).reshape(-1, 1)
        )

        # --- Ordinal: aerodynamic_stability (1 col) ---
        parts.append(
            df["aerodynamic_stability"].map(AERODYNAMIC_MAP).fillna(0).values.astype(np.float64).reshape(-1, 1)
        )

        # --- Ordinal: water_current_impact (1 col) ---
        parts.append(
            df["water_current_impact"].map(WATER_CURRENT_MAP).fillna(0).values.astype(np.float64).reshape(-1, 1)
        )

        return np.hstack(parts)

    @staticmethod
    def _build_feature_names() -> list[str]:
        """Build ordered feature-name list for explainability."""
        names: list[str] = []
        # Numeric + derived (scaled)
        names.extend(NUMERIC_FEATURES)
        names.extend(DERIVED_FEATURES)
        # One-hot: bridge_type
        names.extend(f"bt_{bt.lower().replace(' ', '_')}" for bt in BRIDGE_TYPES)
        # One-hot: soil_type
        names.extend(f"soil_{st.lower().replace(' ', '_')}" for st in SOIL_TYPES)
        # One-hot: climate_condition
        names.extend(f"clim_{cc.lower().replace('/', '_').replace(' ', '_')}" for cc in CLIMATE_CONDITIONS)
        # Ordinals
        names.extend(["traffic_density_ord", "drainage_ord", "aerodynamic_ord", "water_current_ord"])
        return names
