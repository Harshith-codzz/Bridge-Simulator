"""
Health Check API Router — system readiness endpoint.
"""

from __future__ import annotations

import logging

from fastapi import APIRouter

from app.schemas.output_schema import HealthResponse

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/v1", tags=["Health"])


@router.get(
    "/health",
    response_model=HealthResponse,
    summary="System health check",
    description="Returns the readiness status of the database, ML models, and Gemini.",
)
async def health_check() -> HealthResponse:
    """Check connectivity and readiness of all subsystems."""

    # ---- Database ----
    db_connected = False
    try:
        from app.db.database import async_session
        from sqlalchemy import text

        async with async_session() as session:
            await session.execute(text("SELECT 1"))
        db_connected = True
    except Exception as exc:
        logger.debug("DB health check failed: %s", exc)

    # ---- ML models ----
    ml_loaded = False
    try:
        from app.ml.predictor import BridgePredictor

        predictor = BridgePredictor()
        ml_loaded = getattr(predictor, "is_loaded", False)
    except Exception:
        pass

    # ---- Gemini ----
    gemini_available = False
    try:
        from app.gemini.client import gemini_client

        gemini_available = gemini_client.is_available
    except Exception:
        pass

    return HealthResponse(
        db_connected=db_connected,
        ml_models_loaded=ml_loaded,
        gemini_available=gemini_available,
        version="1.0.0",
    )
