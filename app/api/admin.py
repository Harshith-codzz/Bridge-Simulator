"""
Admin API Router — model training, data seeding, and system stats.
"""

from __future__ import annotations

import logging
from typing import Any

from fastapi import APIRouter, HTTPException

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1/admin", tags=["Admin"])


# ---------------------------------------------------------------------------
# POST /api/v1/admin/train — Trigger model retraining
# ---------------------------------------------------------------------------
@router.post(
    "/train",
    summary="Trigger ML model retraining",
    description=(
        "Initiates a full retraining cycle: loads data, trains all models "
        "(Random Forest, XGBoost, Neural Network), evaluates, and saves."
    ),
)
async def trigger_training() -> dict[str, Any]:
    """Start the ML training pipeline."""
    try:
        from app.ml.trainer import Trainer

        trainer = Trainer()
        metrics = trainer.train()
        return {
            "status": "success",
            "message": "Model training completed successfully.",
            "metrics": metrics if isinstance(metrics, dict) else {"info": str(metrics)},
        }
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="ML training module (app.ml.trainer) is not yet available.",
        )
    except Exception as exc:
        logger.error("Training failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Training failed: {exc}",
        )


# ---------------------------------------------------------------------------
# POST /api/v1/admin/seed — Seed engineering constraints
# ---------------------------------------------------------------------------
@router.post(
    "/seed",
    summary="Seed engineering constraints into the database",
    description=(
        "Populates the `engineering_constraints` table with validated "
        "bridge-type limits from AASHTO LRFD standards."
    ),
)
async def seed_constraints() -> dict[str, str]:
    """Insert engineering constraint reference data."""
    try:
        from app.db.seed import seed_engineering_constraints

        await seed_engineering_constraints()
        return {
            "status": "success",
            "message": "Engineering constraints seeded successfully.",
        }
    except ImportError:
        raise HTTPException(
            status_code=503,
            detail="Database seed module (app.db.seed) is not yet available.",
        )
    except Exception as exc:
        logger.error("Seeding failed: %s", exc, exc_info=True)
        raise HTTPException(
            status_code=500,
            detail=f"Seeding failed: {exc}",
        )


# ---------------------------------------------------------------------------
# GET /api/v1/admin/stats — Return model metrics and DB stats
# ---------------------------------------------------------------------------
@router.get(
    "/stats",
    summary="System statistics",
    description="Returns ML model performance metrics and database record counts.",
)
async def get_stats() -> dict[str, Any]:
    """Retrieve current system statistics."""
    stats: dict[str, Any] = {
        "ml_models": {},
        "database": {},
    }

    # ---- ML model metrics ----
    try:
        from app.ml.predictor import BridgePredictor

        predictor = BridgePredictor()
        if hasattr(predictor, "is_loaded") and predictor.is_loaded:
            stats["ml_models"] = {
                "loaded": True,
                "models": getattr(predictor, "model_names", ["RF", "XGB", "NN"]),
                "last_trained": getattr(predictor, "last_trained", "Unknown"),
            }
            if hasattr(predictor, "metrics"):
                stats["ml_models"]["metrics"] = predictor.metrics
        else:
            stats["ml_models"] = {"loaded": False, "message": "Models not trained yet."}
    except ImportError:
        stats["ml_models"] = {"loaded": False, "message": "ML module not available."}

    # ---- Database stats ----
    try:
        from app.db.database import async_session
        from sqlalchemy import text

        async with async_session() as session:
            # Count records in key tables
            for table in [
                "bridge_inputs",
                "bridge_predictions",
                "structural_analyses",
                "engineering_constraints",
                "historical_bridge_data",
            ]:
                try:
                    result = await session.execute(text(f"SELECT COUNT(*) FROM {table}"))
                    count = result.scalar()
                    stats["database"][table] = count
                except Exception:
                    stats["database"][table] = "table not found"
        stats["database"]["connected"] = True
    except ImportError:
        stats["database"] = {"connected": False, "message": "DB module not available."}
    except Exception as exc:
        stats["database"] = {"connected": False, "error": str(exc)}

    # ---- In-memory history count ----
    try:
        from app.api.bridge import _analysis_history

        stats["in_memory_analyses"] = len(_analysis_history)
    except ImportError:
        pass

    return stats
