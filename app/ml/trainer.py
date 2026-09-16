"""
Model Training Orchestrator for Bridge Engineering Recommendation System.

Trains Random Forest, XGBoost, and a PyTorch neural network on synthetic
bridge data, evaluates on a held-out test set, and persists all artefacts.

Usage (via CLI wrapper):
    python scripts/train_model.py --data data/historical_bridges.csv

Programmatic:
    from app.ml.trainer import ModelTrainer
    trainer = ModelTrainer()
    metrics = trainer.train("data/historical_bridges.csv", "app/ml/saved_models")
"""

from __future__ import annotations

import logging
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, RandomForestRegressor
from sklearn.metrics import accuracy_score, mean_squared_error

from app.ml.feature_engineering import FeatureEngineer

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Target columns
# ---------------------------------------------------------------------------

TARGET_CLS = "optimal_framework_class"
TARGET_REG = "safety_score"
NUM_CLASSES = 8  # bridge types

# ---------------------------------------------------------------------------
# Data classes
# ---------------------------------------------------------------------------


@dataclass
class TrainingMetrics:
    """Stores evaluation metrics for all trained models."""

    rf_accuracy: float = 0.0
    xgb_accuracy: float = 0.0
    nn_accuracy: float = 0.0
    ensemble_accuracy: float = 0.0
    rf_rmse: float = 0.0
    xgb_rmse: float = 0.0
    nn_rmse: float = 0.0
    feature_importances: dict[str, float] = field(default_factory=dict)

    def summary(self) -> str:
        lines = [
            "=" * 55,
            "  MODEL TRAINING RESULTS",
            "=" * 55,
            f"  Random Forest  — Acc: {self.rf_accuracy:.4f}  RMSE: {self.rf_rmse:.4f}",
            f"  XGBoost        — Acc: {self.xgb_accuracy:.4f}  RMSE: {self.xgb_rmse:.4f}",
            f"  Neural Network — Acc: {self.nn_accuracy:.4f}  RMSE: {self.nn_rmse:.4f}",
            f"  Ensemble       — Acc: {self.ensemble_accuracy:.4f}",
            "=" * 55,
        ]
        return "\n".join(lines)


# ---------------------------------------------------------------------------
# PyTorch Neural Network Architecture
# ---------------------------------------------------------------------------

def _get_device() -> "torch.device":
    """Select CUDA if available, else CPU."""
    import torch

    if torch.cuda.is_available():
        return torch.device("cuda")
    return torch.device("cpu")


class BridgeNet:
    """PyTorch neural network for bridge engineering prediction.

    This is implemented as a plain class wrapping ``torch.nn.Module`` so the
    module can be imported without requiring torch at import-time (the
    ``torch`` import happens inside methods).  The actual ``nn.Module``
    subclass is built lazily.
    """

    def __new__(cls, n_features: int = 40):
        """Return a ``torch.nn.Module`` instance directly."""
        import torch
        import torch.nn as nn

        class _BridgeNetModule(nn.Module):
            """
            Multi-task neural network:
              • Classification head → bridge framework class (softmax)
              • Regression head → safety score (scalar)
            """

            def __init__(self, n_feat: int) -> None:
                super().__init__()
                self.shared = nn.Sequential(
                    nn.Linear(n_feat, 128),
                    nn.BatchNorm1d(128),
                    nn.ReLU(),
                    nn.Dropout(0.3),
                    nn.Linear(128, 64),
                    nn.BatchNorm1d(64),
                    nn.ReLU(),
                    nn.Dropout(0.2),
                    nn.Linear(64, 32),
                    nn.ReLU(),
                )
                self.cls_head = nn.Linear(32, NUM_CLASSES)
                self.reg_head = nn.Linear(32, 1)

            def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
                h = self.shared(x)
                cls_logits = self.cls_head(h)
                reg_out = self.reg_head(h).squeeze(-1)
                return cls_logits, reg_out

        return _BridgeNetModule(n_features)


# ---------------------------------------------------------------------------
# Trainer
# ---------------------------------------------------------------------------

class ModelTrainer:
    """
    End-to-end training orchestrator.

    1. Load & preprocess data
    2. Train RF, XGBoost, NN
    3. Evaluate on test split
    4. Persist models & scaler
    """

    def train(
        self,
        data_path: str | Path,
        model_dir: str | Path,
    ) -> TrainingMetrics:
        """Run the full training pipeline.

        Parameters
        ----------
        data_path : str | Path
            Path to the CSV training data.
        model_dir : str | Path
            Directory where trained models will be saved.

        Returns
        -------
        TrainingMetrics
            Accuracy, RMSE, and feature-importance metrics.
        """
        data_path = Path(data_path)
        model_dir = Path(model_dir)
        model_dir.mkdir(parents=True, exist_ok=True)

        # 1. Load data
        print(f"Loading data from {data_path}...")
        df = pd.read_csv(data_path)
        print(f"  Loaded {len(df):,} records, {df.shape[1]} columns.")

        # 2. Feature engineering
        print("Running feature engineering...")
        fe = FeatureEngineer()
        X = fe.fit_transform(df)
        y_cls = df[TARGET_CLS].values.astype(np.int64)
        y_reg = df[TARGET_REG].values.astype(np.float64)
        print(f"  Feature matrix: {X.shape}")

        # 3. Train/val/test split (70/15/15, stratified by class)
        from sklearn.model_selection import train_test_split

        X_train, X_temp, y_cls_train, y_cls_temp, y_reg_train, y_reg_temp = train_test_split(
            X, y_cls, y_reg, test_size=0.30, random_state=42, stratify=y_cls,
        )
        X_val, X_test, y_cls_val, y_cls_test, y_reg_val, y_reg_test = train_test_split(
            X_temp, y_cls_temp, y_reg_temp, test_size=0.50, random_state=42, stratify=y_cls_temp,
        )
        print(f"  Splits — train: {len(X_train)}, val: {len(X_val)}, test: {len(X_test)}")

        metrics = TrainingMetrics()

        # 4. Random Forest
        print("\n[1/3] Training Random Forest...")
        rf_clf, rf_reg = self._train_rf(X_train, y_cls_train, y_reg_train)
        rf_cls_pred = rf_clf.predict(X_test)
        rf_reg_pred = rf_reg.predict(X_test)
        metrics.rf_accuracy = accuracy_score(y_cls_test, rf_cls_pred)
        metrics.rf_rmse = float(np.sqrt(mean_squared_error(y_reg_test, rf_reg_pred)))
        print(f"  RF — Accuracy: {metrics.rf_accuracy:.4f}  RMSE: {metrics.rf_rmse:.4f}")

        # Feature importances from RF
        feat_names = fe.feature_names
        importances = rf_clf.feature_importances_
        top_k = min(15, len(feat_names))
        top_idx = np.argsort(importances)[-top_k:][::-1]
        metrics.feature_importances = {
            feat_names[i]: round(float(importances[i]), 6) for i in top_idx
        }

        # 5. XGBoost
        print("\n[2/3] Training XGBoost...")
        xgb_clf, xgb_reg = self._train_xgb(X_train, y_cls_train, y_reg_train)
        xgb_cls_pred = xgb_clf.predict(X_test)
        xgb_reg_pred = xgb_reg.predict(X_test)
        metrics.xgb_accuracy = accuracy_score(y_cls_test, xgb_cls_pred)
        metrics.xgb_rmse = float(np.sqrt(mean_squared_error(y_reg_test, xgb_reg_pred)))
        print(f"  XGB — Accuracy: {metrics.xgb_accuracy:.4f}  RMSE: {metrics.xgb_rmse:.4f}")

        # 6. Neural Network
        print("\n[3/3] Training Neural Network...")
        nn_model = self._train_nn(
            X_train, y_cls_train, y_reg_train,
            X_val, y_cls_val, y_reg_val,
            n_features=X.shape[1],
        )
        nn_cls_pred, nn_reg_pred = self._evaluate_nn(nn_model, X_test)
        metrics.nn_accuracy = accuracy_score(y_cls_test, nn_cls_pred)
        metrics.nn_rmse = float(np.sqrt(mean_squared_error(y_reg_test, nn_reg_pred)))
        print(f"  NN  — Accuracy: {metrics.nn_accuracy:.4f}  RMSE: {metrics.nn_rmse:.4f}")

        # 7. Ensemble evaluation
        print("\nEvaluating ensemble...")
        ens_cls_pred = self._ensemble_vote(rf_cls_pred, xgb_cls_pred, nn_cls_pred)
        metrics.ensemble_accuracy = accuracy_score(y_cls_test, ens_cls_pred)
        print(f"  Ensemble Accuracy: {metrics.ensemble_accuracy:.4f}")

        # 8. Save everything
        print(f"\nSaving models to {model_dir}...")
        joblib.dump(rf_clf, model_dir / "rf_model.joblib")
        joblib.dump(rf_reg, model_dir / "rf_regressor.joblib")
        joblib.dump(xgb_clf, model_dir / "xgb_model.joblib")
        joblib.dump(xgb_reg, model_dir / "xgb_regressor.joblib")

        import torch
        torch.save(nn_model.state_dict(), model_dir / "nn_model.pt")

        fe.save_scaler(model_dir / "feature_scaler.joblib")

        print("[SUCCESS] All models and scaler saved.")
        print(metrics.summary())

        return metrics

    # ------------------------------------------------------------------
    # Model-specific training methods
    # ------------------------------------------------------------------

    @staticmethod
    def _train_rf(
        X: np.ndarray,
        y_cls: np.ndarray,
        y_reg: np.ndarray,
    ) -> tuple[RandomForestClassifier, RandomForestRegressor]:
        """Train Random Forest classifier and regressor."""
        clf = RandomForestClassifier(
            n_estimators=200, max_depth=20, random_state=42, n_jobs=-1,
        )
        clf.fit(X, y_cls)

        reg = RandomForestRegressor(
            n_estimators=200, max_depth=20, random_state=42, n_jobs=-1,
        )
        reg.fit(X, y_reg)
        return clf, reg

    @staticmethod
    def _train_xgb(
        X: np.ndarray,
        y_cls: np.ndarray,
        y_reg: np.ndarray,
    ) -> tuple[Any, Any]:
        """Train XGBoost classifier and regressor."""
        from xgboost import XGBClassifier, XGBRegressor

        clf = XGBClassifier(
            n_estimators=300,
            max_depth=8,
            learning_rate=0.1,
            use_label_encoder=False,
            eval_metric="mlogloss",
            random_state=42,
            n_jobs=-1,
            verbosity=0,
        )
        clf.fit(X, y_cls)

        reg = XGBRegressor(
            n_estimators=300,
            max_depth=8,
            learning_rate=0.1,
            eval_metric="rmse",
            random_state=42,
            n_jobs=-1,
            verbosity=0,
        )
        reg.fit(X, y_reg)
        return clf, reg

    @staticmethod
    def _train_nn(
        X_train: np.ndarray,
        y_cls_train: np.ndarray,
        y_reg_train: np.ndarray,
        X_val: np.ndarray,
        y_cls_val: np.ndarray,
        y_reg_val: np.ndarray,
        n_features: int,
        epochs: int = 100,
        batch_size: int = 64,
        patience: int = 15,
    ) -> Any:
        """Train PyTorch neural network with early stopping."""
        import torch
        import torch.nn as nn
        from torch.utils.data import DataLoader, TensorDataset

        device = _get_device()
        print(f"  Using device: {device}")

        model = BridgeNet(n_features=n_features)
        model = model.to(device)

        optimiser = torch.optim.Adam(model.parameters(), lr=0.001, weight_decay=1e-4)
        cls_loss_fn = nn.CrossEntropyLoss()
        reg_loss_fn = nn.MSELoss()

        # Convert to tensors
        train_ds = TensorDataset(
            torch.tensor(X_train, dtype=torch.float32),
            torch.tensor(y_cls_train, dtype=torch.long),
            torch.tensor(y_reg_train, dtype=torch.float32),
        )
        val_ds = TensorDataset(
            torch.tensor(X_val, dtype=torch.float32),
            torch.tensor(y_cls_val, dtype=torch.long),
            torch.tensor(y_reg_val, dtype=torch.float32),
        )
        train_loader = DataLoader(train_ds, batch_size=batch_size, shuffle=True)
        val_loader = DataLoader(val_ds, batch_size=batch_size)

        best_val_loss = float("inf")
        best_state: dict[str, Any] = {}
        patience_counter = 0

        for epoch in range(1, epochs + 1):
            # --- Training ---
            model.train()
            train_loss = 0.0
            for xb, yc, yr in train_loader:
                xb, yc, yr = xb.to(device), yc.to(device), yr.to(device)
                optimiser.zero_grad()
                cls_logits, reg_out = model(xb)
                loss = cls_loss_fn(cls_logits, yc) + 0.1 * reg_loss_fn(reg_out, yr)
                loss.backward()
                optimiser.step()
                train_loss += loss.item() * xb.size(0)
            train_loss /= len(train_ds)

            # --- Validation ---
            model.eval()
            val_loss = 0.0
            with torch.no_grad():
                for xb, yc, yr in val_loader:
                    xb, yc, yr = xb.to(device), yc.to(device), yr.to(device)
                    cls_logits, reg_out = model(xb)
                    loss = cls_loss_fn(cls_logits, yc) + 0.1 * reg_loss_fn(reg_out, yr)
                    val_loss += loss.item() * xb.size(0)
            val_loss /= len(val_ds)

            if epoch % 10 == 0 or epoch == 1:
                print(f"  Epoch {epoch:>3d}/{epochs}  train_loss={train_loss:.4f}  val_loss={val_loss:.4f}")

            # Early stopping
            if val_loss < best_val_loss:
                best_val_loss = val_loss
                best_state = {k: v.cpu().clone() for k, v in model.state_dict().items()}
                patience_counter = 0
            else:
                patience_counter += 1
                if patience_counter >= patience:
                    print(f"  Early stopping at epoch {epoch} (patience={patience}).")
                    break

        # Restore best weights
        model.load_state_dict(best_state)
        model = model.to("cpu")
        model.eval()
        return model

    @staticmethod
    def _evaluate_nn(
        model: Any,
        X_test: np.ndarray,
    ) -> tuple[np.ndarray, np.ndarray]:
        """Evaluate NN on test set, return (class_preds, reg_preds)."""
        import torch

        model.eval()
        with torch.no_grad():
            x_tensor = torch.tensor(X_test, dtype=torch.float32)
            cls_logits, reg_out = model(x_tensor)
            cls_pred = torch.argmax(cls_logits, dim=1).numpy()
            reg_pred = reg_out.numpy()
        return cls_pred, reg_pred

    @staticmethod
    def _ensemble_vote(
        rf_pred: np.ndarray,
        xgb_pred: np.ndarray,
        nn_pred: np.ndarray,
    ) -> np.ndarray:
        """Weighted majority vote across three models."""
        weights = [0.3, 0.4, 0.3]  # RF, XGB, NN
        all_preds = np.stack([rf_pred, xgb_pred, nn_pred], axis=0)  # (3, n)
        n_samples = all_preds.shape[1]
        result = np.zeros(n_samples, dtype=np.int64)

        for i in range(n_samples):
            vote_counts: dict[int, float] = {}
            for m in range(3):
                cls = int(all_preds[m, i])
                vote_counts[cls] = vote_counts.get(cls, 0.0) + weights[m]
            result[i] = max(vote_counts, key=vote_counts.get)  # type: ignore[arg-type]

        return result
