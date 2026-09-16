"""
Bridge Engineering ML Predictor — Ensemble Inference Pipeline.

Loads pre-trained Random Forest, XGBoost, and PyTorch neural network models
and produces ensemble predictions for bridge framework classification,
safety scoring, and risk assessment.
"""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import numpy as np

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Bridge type label map (must match training data generator)
# ---------------------------------------------------------------------------

BRIDGE_TYPE_NAMES: list[str] = [
    "Beam Bridge", "Arch Bridge", "Truss Bridge", "Suspension Bridge",
    "Cable-Stayed Bridge", "Cantilever Bridge", "Tied-Arch Bridge", "Box Girder Bridge",
]

DURABILITY_LABELS: dict[int, str] = {0: "Poor", 1: "Fair", 2: "Good", 3: "Excellent"}
RISK_LABELS: dict[int, str] = {0: "Low", 1: "Medium", 2: "High", 3: "Critical"}

# Ensemble weights (XGBoost slightly favoured for tabular data)
ENSEMBLE_WEIGHTS: dict[str, float] = {"rf": 0.3, "xgb": 0.4, "nn": 0.3}


# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------

@dataclass
class MLPrediction:
    """Container for ensemble prediction results."""

    framework_class: int
    framework_name: str
    safety_score: float
    durability_class: int
    risk_level: int
    confidence: float
    model_contributions: dict[str, Any] = field(default_factory=dict)

    @property
    def durability_label(self) -> str:
        return DURABILITY_LABELS.get(self.durability_class, "Unknown")

    @property
    def risk_label(self) -> str:
        return RISK_LABELS.get(self.risk_level, "Unknown")

    def to_dict(self) -> dict[str, Any]:
        """Serialise for API responses."""
        return {
            "framework_class": self.framework_class,
            "framework_name": self.framework_name,
            "safety_score": round(self.safety_score, 2),
            "durability_class": self.durability_class,
            "durability_label": self.durability_label,
            "risk_level": self.risk_level,
            "risk_label": self.risk_label,
            "confidence": round(self.confidence, 4),
            "model_contributions": self.model_contributions,
        }


# ---------------------------------------------------------------------------
# PyTorch model wrapper (lazy import to avoid hard dep at import time)
# ---------------------------------------------------------------------------

def _load_nn_model(path: Path, n_features: int) -> Any:
    """Load the PyTorch neural network model from disk.

    Returns
    -------
    torch.nn.Module or None
        The loaded model in eval mode, or ``None`` on failure.
    """
    try:
        import torch
        from app.ml.trainer import BridgeNet  # reuse architecture definition

        model = BridgeNet(n_features=n_features)
        state = torch.load(path, map_location="cpu", weights_only=False)
        model.load_state_dict(state)
        model.eval()
        logger.info("Neural network loaded ← %s", path)
        return model
    except Exception as exc:  # noqa: BLE001
        logger.warning("Failed to load NN model (%s): %s", path, exc)
        return None


# ---------------------------------------------------------------------------
# Predictor
# ---------------------------------------------------------------------------

class BridgePredictor:
    """
    Ensemble inference engine.

    Combines Random Forest, XGBoost, and a PyTorch neural network to
    produce robust bridge engineering predictions.

    Usage
    -----
    >>> predictor = BridgePredictor()
    >>> predictor.load_models("app/ml/saved_models")
    >>> result = predictor.predict(input_dict)
    """

    def __init__(self) -> None:
        self._rf_clf: Any = None
        self._rf_reg: Any = None
        self._xgb_clf: Any = None
        self._xgb_reg: Any = None
        self._nn_model: Any = None
        self._feature_engineer: Any = None
        self._loaded: bool = False

    # ------------------------------------------------------------------
    # Model loading
    # ------------------------------------------------------------------

    def load_models(self, model_dir: str | Path) -> bool:
        """Load all saved models from *model_dir*.

        Returns ``True`` if at least one model was loaded successfully.
        """
        import joblib

        model_dir = Path(model_dir)
        if not model_dir.exists():
            logger.warning("Model directory does not exist: %s", model_dir)
            return False

        loaded_any = False

        # --- Feature engineer / scaler ---
        scaler_path = model_dir / "feature_scaler.joblib"
        if scaler_path.exists():
            from app.ml.feature_engineering import FeatureEngineer

            self._feature_engineer = FeatureEngineer()
            self._feature_engineer.load_scaler(scaler_path)
            loaded_any = True
        else:
            logger.warning("Feature scaler not found: %s", scaler_path)

        # --- Random Forest ---
        rf_clf_path = model_dir / "rf_model.joblib"
        rf_reg_path = model_dir / "rf_regressor.joblib"
        if rf_clf_path.exists():
            self._rf_clf = joblib.load(rf_clf_path)
            logger.info("RF classifier loaded ← %s", rf_clf_path)
            loaded_any = True
        if rf_reg_path.exists():
            self._rf_reg = joblib.load(rf_reg_path)
            logger.info("RF regressor loaded ← %s", rf_reg_path)

        # --- XGBoost ---
        xgb_clf_path = model_dir / "xgb_model.joblib"
        xgb_reg_path = model_dir / "xgb_regressor.joblib"
        if xgb_clf_path.exists():
            self._xgb_clf = joblib.load(xgb_clf_path)
            logger.info("XGB classifier loaded ← %s", xgb_clf_path)
            loaded_any = True
        if xgb_reg_path.exists():
            self._xgb_reg = joblib.load(xgb_reg_path)
            logger.info("XGB regressor loaded ← %s", xgb_reg_path)

        # --- Neural Network ---
        nn_path = model_dir / "nn_model.pt"
        if nn_path.exists() and self._feature_engineer is not None:
            n_features = self._feature_engineer.n_features
            self._nn_model = _load_nn_model(nn_path, n_features)
            if self._nn_model is not None:
                loaded_any = True

        self._loaded = loaded_any
        if loaded_any:
            logger.info("BridgePredictor ready (models loaded from %s).", model_dir)
        else:
            logger.warning("No models were loaded from %s.", model_dir)
        return loaded_any

    @property
    def is_loaded(self) -> bool:
        """Whether at least one model has been loaded."""
        return self._loaded

    # ------------------------------------------------------------------
    # Inference
    # ------------------------------------------------------------------

    def predict(self, input_data: dict[str, Any]) -> Optional[MLPrediction]:
        """Run ensemble inference on a single input record.

        Parameters
        ----------
        input_data : dict
            Bridge parameter dictionary with feature columns.

        Returns
        -------
        MLPrediction or None
            Prediction result, or ``None`` if models are not loaded.
        """
        if not self._loaded or self._feature_engineer is None:
            logger.warning("Models not loaded — returning None.")
            return None

        # --- Feature extraction ---
        X = self._feature_engineer.transform(input_data)  # shape (1, n_features)

        # --- Collect per-model predictions ---
        cls_preds: list[int] = []
        reg_preds: list[float] = []
        contributions: dict[str, Any] = {}

        # Random Forest
        if self._rf_clf is not None:
            rf_cls = int(self._rf_clf.predict(X)[0])
            rf_reg = float(self._rf_reg.predict(X)[0]) if self._rf_reg else 50.0
            cls_preds.append(rf_cls)
            reg_preds.append(rf_reg)
            contributions["rf"] = {"class": rf_cls, "safety": round(rf_reg, 2)}

        # XGBoost
        if self._xgb_clf is not None:
            xgb_cls = int(self._xgb_clf.predict(X)[0])
            xgb_reg = float(self._xgb_reg.predict(X)[0]) if self._xgb_reg else 50.0
            cls_preds.append(xgb_cls)
            reg_preds.append(xgb_reg)
            contributions["xgb"] = {"class": xgb_cls, "safety": round(xgb_reg, 2)}

        # Neural Network
        if self._nn_model is not None:
            nn_cls, nn_reg = self._predict_nn(X)
            cls_preds.append(nn_cls)
            reg_preds.append(nn_reg)
            contributions["nn"] = {"class": nn_cls, "safety": round(nn_reg, 2)}

        if not cls_preds:
            return None

        # --- Ensemble ---
        framework_class = self._ensemble_classification(cls_preds, contributions)
        safety_score = self._ensemble_regression(reg_preds, contributions)
        confidence = self._compute_confidence(cls_preds)

        # Derive durability and risk from safety score heuristics
        durability_class = self._infer_durability(safety_score)
        risk_level = self._infer_risk(safety_score, input_data)

        framework_name = (
            BRIDGE_TYPE_NAMES[framework_class]
            if 0 <= framework_class < len(BRIDGE_TYPE_NAMES)
            else "Unknown"
        )

        return MLPrediction(
            framework_class=framework_class,
            framework_name=framework_name,
            safety_score=float(np.clip(safety_score, 0.0, 100.0)),
            durability_class=durability_class,
            risk_level=risk_level,
            confidence=confidence,
            model_contributions=contributions,
        )

    # ------------------------------------------------------------------
    # Internal helpers
    # ------------------------------------------------------------------

    def _predict_nn(self, X: np.ndarray) -> tuple[int, float]:
        """Run PyTorch forward pass and return (class, safety_score)."""
        import torch

        with torch.no_grad():
            x_tensor = torch.tensor(X, dtype=torch.float32)
            cls_logits, reg_out = self._nn_model(x_tensor)
            cls_pred = int(torch.argmax(cls_logits, dim=1).item())
            reg_pred = float(reg_out.item())
        return cls_pred, reg_pred

    @staticmethod
    def _ensemble_classification(
        preds: list[int],
        contributions: dict[str, Any],
    ) -> int:
        """Weighted majority vote across models."""
        weight_keys = list(ENSEMBLE_WEIGHTS.keys())
        available = list(contributions.keys())

        vote_counts: dict[int, float] = {}
        for key in available:
            w = ENSEMBLE_WEIGHTS.get(key, 1.0 / len(available))
            cls = contributions[key]["class"]
            vote_counts[cls] = vote_counts.get(cls, 0.0) + w

        return max(vote_counts, key=vote_counts.get)  # type: ignore[arg-type]

    @staticmethod
    def _ensemble_regression(
        preds: list[float],
        contributions: dict[str, Any],
    ) -> float:
        """Weighted average of safety-score predictions."""
        available = list(contributions.keys())
        total_w = 0.0
        weighted_sum = 0.0
        for key in available:
            w = ENSEMBLE_WEIGHTS.get(key, 1.0 / len(available))
            weighted_sum += contributions[key]["safety"] * w
            total_w += w
        return weighted_sum / max(total_w, 1e-9)

    @staticmethod
    def _compute_confidence(cls_preds: list[int]) -> float:
        """Agreement ratio among model predictions."""
        if not cls_preds:
            return 0.0
        from collections import Counter

        counts = Counter(cls_preds)
        most_common_count = counts.most_common(1)[0][1]
        return most_common_count / len(cls_preds)

    @staticmethod
    def _infer_durability(safety_score: float) -> int:
        """Map safety score to durability class for inference."""
        if safety_score >= 80:
            return 3
        elif safety_score >= 60:
            return 2
        elif safety_score >= 40:
            return 1
        return 0

    @staticmethod
    def _infer_risk(safety_score: float, data: dict[str, Any]) -> int:
        """Infer risk level from safety score and environmental factors."""
        eq = data.get("earthquake_load", 0.0)
        wind = data.get("wind_load", 0.0)
        risk_score = (100.0 - safety_score) * 0.5 + eq * 2.0 + (wind / 500.0) * 10.0
        if risk_score > 55:
            return 3
        elif risk_score > 35:
            return 2
        elif risk_score > 18:
            return 1
        return 0
