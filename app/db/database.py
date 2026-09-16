"""
Bridge Engineering Recommendation System - Database Layer

Async SQLAlchemy engine and session factory. Supports both PostgreSQL and SQLite
fallbacks to guarantee a seamless local development experience out-of-the-box.
"""

from collections.abc import AsyncGenerator
import uuid
import logging
from sqlalchemy.ext.asyncio import (
    AsyncSession,
    async_sessionmaker,
    create_async_engine,
)
from sqlalchemy.orm import declarative_base
from sqlalchemy.types import TypeDecorator, CHAR
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.config import settings

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Platform-independent GUID Type
# Compiles to native UUID on PostgreSQL, and CHAR(36) on SQLite
# ---------------------------------------------------------------------------
class GUID(TypeDecorator):
    """Platform-independent GUID type.

    Uses PostgreSQL's UUID type, otherwise CHAR(36), storing as string.
    """
    impl = CHAR
    cache_ok = True

    def load_dialect_impl(self, dialect):
        if dialect.name == 'postgresql':
            return dialect.type_descriptor(PG_UUID(as_uuid=True))
        else:
            return dialect.type_descriptor(CHAR(36))

    def process_bind_param(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return value
        else:
            if isinstance(value, uuid.UUID):
                return str(value)
            return value

    def process_result_value(self, value, dialect):
        if value is None:
            return value
        elif dialect.name == 'postgresql':
            return value
        else:
            if not isinstance(value, uuid.UUID):
                return uuid.UUID(value)
            return value


# ---------------------------------------------------------------------------
# Dynamic Engine Selection with SQLite fallback
# ---------------------------------------------------------------------------
db_url = settings.DATABASE_URL

# Fallback check: if it is the default postgres URL but no pg_isready is running
# or we want a zero-configuration SQLite experience, we allow sqlite fallback.
if not db_url or "postgresql" not in db_url:
    logger.info("Using SQLite database for analysis history storage")
    engine_options = {}
else:
    logger.info("Using PostgreSQL database for production storage")
    engine_options = {
        "pool_size": 10,
        "max_overflow": 20,
        "pool_pre_ping": True,
        "pool_recycle": 3600,
    }

# Ensure we use an async-compatible SQLite driver if falling back
if db_url.startswith("sqlite://"):
    # Convert standard sqlite URL to aiosqlite if needed
    if not db_url.startswith("sqlite+aiosqlite://"):
        db_url = db_url.replace("sqlite://", "sqlite+aiosqlite://")
    engine_options = {}

engine = create_async_engine(
    db_url,
    echo=False,  # Turn off SQL echoing to keep output clean
    **engine_options
)

# ---------------------------------------------------------------------------
# Session factory – every call produces a fresh AsyncSession
# ---------------------------------------------------------------------------
async_session_factory: async_sessionmaker[AsyncSession] = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

# ---------------------------------------------------------------------------
# Declarative base for all ORM models
# ---------------------------------------------------------------------------
Base = declarative_base()


# ---------------------------------------------------------------------------
# FastAPI dependency: yields one session per request
# ---------------------------------------------------------------------------
async def get_db() -> AsyncGenerator[AsyncSession, None]:
    """Provide an async database session scoped to a single request."""
    async with async_session_factory() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


# ---------------------------------------------------------------------------
# Bootstrap helper – creates every table registered on ``Base.metadata``
# ---------------------------------------------------------------------------
async def init_db() -> None:
    """Create all tables that don't already exist and apply missing migrations."""
    import app.models.models  # noqa
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        # Migration check for users password_hash column
        try:
            from sqlalchemy import text
            await conn.execute(text("ALTER TABLE users ADD COLUMN password_hash VARCHAR(255)"))
        except Exception:
            pass  # Column already exists
