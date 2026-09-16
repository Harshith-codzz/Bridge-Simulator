"""
Bridge Engineering Recommendation System — FastAPI Application Entry Point.

Start with:
    uvicorn app.main:app --reload
"""

from __future__ import annotations

import logging
from contextlib import asynccontextmanager
from typing import AsyncIterator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import bridge, admin, health, auth
from app.config import settings

# ---------------------------------------------------------------------------
# Logging configuration
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.DEBUG if settings.APP_DEBUG else logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Application lifespan (startup / shutdown)
# ---------------------------------------------------------------------------
@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """Manage startup and shutdown tasks."""

    # ---- Startup ----
    logger.info("Starting Bridge Engineering Recommendation System v1.0.0")

    # 1. Initialise database tables
    try:
        from app.db.database import init_db
        from app.db.seed import seed_engineering_constraints

        await init_db()
        await seed_engineering_constraints()
        logger.info("Database initialised and seeded.")
    except Exception as exc:
        logger.warning("Database initialisation skipped: %s", exc)

    # 2. Load ML models (if previously trained)
    try:
        from app.ml.predictor import BridgePredictor

        predictor = BridgePredictor()
        predictor.load_models(settings.MODEL_DIR)
        logger.info("ML models loaded from %s", settings.MODEL_DIR)
    except Exception as exc:
        logger.info("ML models not loaded (%s) — ML layer will be skipped.", exc)

    # 3. Log Gemini availability
    try:
        from app.gemini.client import gemini_client

        if gemini_client.is_available:
            logger.info("Gemini reasoning layer available (model=%s).", settings.GEMINI_MODEL)
        else:
            logger.info("Gemini reasoning layer disabled (no API key).")
    except Exception:
        logger.info("Gemini module not importable — reasoning layer disabled.")

    yield  # ← application runs here

    # ---- Shutdown ----
    logger.info("Shutting down Bridge Engineering Recommendation System.")


# ---------------------------------------------------------------------------
# FastAPI application instance
# ---------------------------------------------------------------------------
app = FastAPI(
    title="Bridge Engineering Recommendation System",
    description=(
        "AI-powered structural engineering analysis and bridge design "
        "recommendation engine.  All calculations are performed locally "
        "using AASHTO LRFD standards.  Gemini 2.5 Flash provides an "
        "optional reasoning/explanation layer."
    ),
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
)

# ---------------------------------------------------------------------------
# Middleware
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Routers
# ---------------------------------------------------------------------------
app.include_router(auth.router)
app.include_router(bridge.router)
app.include_router(admin.router)
app.include_router(health.router)


# ---------------------------------------------------------------------------
# Root endpoint (convenience)
# ---------------------------------------------------------------------------
@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    """API root — returns a welcome message."""
    return {
        "service": "Bridge Engineering Recommendation System",
        "version": "1.0.0",
        "docs": "/docs",
    }
