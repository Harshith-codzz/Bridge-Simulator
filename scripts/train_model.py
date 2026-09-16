"""
CLI script to train bridge engineering ML models.

Usage:
    python scripts/train_model.py
    python scripts/train_model.py --data data/historical_bridges.csv --model-dir app/ml/saved_models
"""

from __future__ import annotations

import argparse
import sys

# Ensure project root is on the import path
sys.path.insert(0, ".")

from app.ml.trainer import ModelTrainer


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Train bridge engineering ML models (RF + XGBoost + Neural Network).",
    )
    parser.add_argument(
        "--data",
        default="data/historical_bridges.csv",
        help="Path to training CSV (default: data/historical_bridges.csv).",
    )
    parser.add_argument(
        "--model-dir",
        default="app/ml/saved_models",
        help="Directory to save trained models (default: app/ml/saved_models).",
    )
    args = parser.parse_args()

    trainer = ModelTrainer()
    metrics = trainer.train(args.data, args.model_dir)

    print()
    print(f"RF  Accuracy : {metrics.rf_accuracy:.4f}")
    print(f"XGB Accuracy : {metrics.xgb_accuracy:.4f}")
    print(f"NN  Accuracy : {metrics.nn_accuracy:.4f}")
    print(f"Ensemble Acc : {metrics.ensemble_accuracy:.4f}")

    if metrics.feature_importances:
        print("\nTop Feature Importances (RF):")
        for feat, imp in list(metrics.feature_importances.items())[:10]:
            print(f"  {feat:<30s}  {imp:.6f}")


if __name__ == "__main__":
    main()
