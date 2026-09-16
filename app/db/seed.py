"""
Bridge Engineering Recommendation System - Seed Data

Populates the ``engineering_constraints`` table with AASHTO-derived
feasibility parameters for every supported bridge type.

The function is **idempotent**: it checks for existing rows before
inserting and will skip seeding if data is already present.
"""

from __future__ import annotations

import logging

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.database import async_session_factory
from app.models.models import EngineeringConstraint

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Seed data – one entry per bridge type
# ---------------------------------------------------------------------------
BRIDGE_CONSTRAINTS: list[dict] = [
    {
        "bridge_type": "Beam Bridge",
        "min_span": 5.0,
        "max_span": 80.0,
        "max_load_per_meter": 120.0,
        "compatible_soils": ["Rock", "Gravel", "Sand", "Clay", "Mixed Soil"],
        "compatible_materials": ["RC", "Prestressed", "Steel"],
        "notes": (
            "Simplest and most economical bridge type. Best suited for "
            "short-to-medium spans with moderate loading. Widely used for "
            "highway overpasses and pedestrian crossings."
        ),
    },
    {
        "bridge_type": "Arch Bridge",
        "min_span": 20.0,
        "max_span": 490.0,
        "max_load_per_meter": 200.0,
        "compatible_soils": ["Rock", "Gravel"],
        "compatible_materials": ["RC", "Prestressed", "Steel", "Composite"],
        "notes": (
            "Transfers loads primarily through compression into the "
            "abutments. Requires strong foundation material. Aesthetically "
            "favoured for valley and river crossings."
        ),
    },
    {
        "bridge_type": "Truss Bridge",
        "min_span": 15.0,
        "max_span": 165.0,
        "max_load_per_meter": 150.0,
        "compatible_soils": ["Rock", "Gravel", "Sand"],
        "compatible_materials": ["Steel", "Composite"],
        "notes": (
            "Uses triangulated members to distribute loads efficiently. "
            "Good strength-to-weight ratio. Common for railway and "
            "medium-span highway bridges."
        ),
    },
    {
        "bridge_type": "Suspension Bridge",
        "min_span": 100.0,
        "max_span": 2100.0,
        "max_load_per_meter": 80.0,
        "compatible_soils": ["Rock"],
        "compatible_materials": ["Steel", "Composite"],
        "notes": (
            "Designed for very long spans. Main cables carry the deck load "
            "to towers and anchorages. Requires deep, competent rock "
            "foundations for anchorage blocks."
        ),
    },
    {
        "bridge_type": "Cable-Stayed Bridge",
        "min_span": 50.0,
        "max_span": 900.0,
        "max_load_per_meter": 100.0,
        "compatible_soils": ["Rock", "Gravel"],
        "compatible_materials": ["Steel", "Composite", "Prestressed"],
        "notes": (
            "Cables run directly from towers to the deck, providing both "
            "vertical and horizontal restraint. Economical alternative to "
            "suspension bridges for medium-to-long spans."
        ),
    },
    {
        "bridge_type": "Cantilever Bridge",
        "min_span": 20.0,
        "max_span": 500.0,
        "max_load_per_meter": 130.0,
        "compatible_soils": ["Rock", "Gravel", "Sand"],
        "compatible_materials": ["Steel", "Prestressed", "RC"],
        "notes": (
            "Built outward from piers without falsework. Well-suited for "
            "sites where temporary supports are impractical, such as deep "
            "gorges and busy waterways."
        ),
    },
    {
        "bridge_type": "Tied-Arch Bridge",
        "min_span": 30.0,
        "max_span": 400.0,
        "max_load_per_meter": 140.0,
        "compatible_soils": ["Rock", "Gravel"],
        "compatible_materials": ["Steel", "Composite"],
        "notes": (
            "The tie (deck) absorbs the horizontal thrust, eliminating the "
            "need for massive abutments. Ideal where foundation conditions "
            "cannot resist large horizontal forces."
        ),
    },
    {
        "bridge_type": "Box Girder Bridge",
        "min_span": 25.0,
        "max_span": 300.0,
        "max_load_per_meter": 160.0,
        "compatible_soils": ["Rock", "Gravel", "Sand", "Clay"],
        "compatible_materials": ["Prestressed", "RC", "Steel"],
        "notes": (
            "Closed cross-section provides excellent torsional rigidity. "
            "Preferred for curved alignments and where aerodynamic "
            "stability is important."
        ),
    },
]


async def seed_default_account() -> None:
    """Ensure bridge@gmail.com account exists with password 1234567."""
    from app.models.models import User
    from app.api.auth import hash_password

    async with async_session_factory() as session:
        result = await session.execute(
            select(User).where(User.email == "bridge@gmail.com")
        )
        if result.scalar_one_or_none() is None:
            user = User(
                name="Bridge Simulator Admin",
                email="bridge@gmail.com",
                password_hash=hash_password("1234567"),
            )
            session.add(user)
            await session.commit()
            logger.info("Seeded default account bridge@gmail.com")


async def seed_engineering_constraints() -> None:
    """Insert default engineering constraints if the table is empty.

    This function is safe to call on every application startup – it will
    silently do nothing when data already exists.
    """
    await seed_default_account()
    async with async_session_factory() as session:
        session: AsyncSession

        # Check whether any rows already exist
        result = await session.execute(
            select(EngineeringConstraint).limit(1)
        )
        if result.scalars().first() is not None:
            logger.info(
                "Engineering constraints already seeded – skipping."
            )
            return

        # Bulk-insert all constraint rows
        constraints = [
            EngineeringConstraint(**data) for data in BRIDGE_CONSTRAINTS
        ]
        session.add_all(constraints)
        await session.commit()

        logger.info(
            "Seeded %d engineering constraint rows.", len(constraints)
        )
