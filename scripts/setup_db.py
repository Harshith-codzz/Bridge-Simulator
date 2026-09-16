"""
Database Setup Script — creates tables and seeds engineering constraints.

Usage:
    python scripts/setup_db.py
"""

import asyncio
import sys
from pathlib import Path

# Ensure project root is on sys.path so ``app.*`` imports work
_project_root = str(Path(__file__).resolve().parent.parent)
if _project_root not in sys.path:
    sys.path.insert(0, _project_root)


async def main() -> None:
    """Create database tables and seed initial data."""
    print("=" * 60)
    print("  Bridge Engineering Recommendation System — DB Setup")
    print("=" * 60)

    # ---- 1. Create tables ----
    print("\n[1/2] Creating database tables …")
    try:
        from app.db.database import init_db

        await init_db()
        print("  [SUCCESS] Tables created successfully.")
    except ImportError as exc:
        print(f"  [ERROR] Database module not available: {exc}")
        print("    Make sure app/db/database.py exists with init_db().")
        return
    except Exception as exc:
        print(f"  [ERROR] Table creation failed: {exc}")
        print("    Is PostgreSQL running?  Check DATABASE_URL in .env")
        return

    # ---- 2. Seed constraints ----
    print("\n[2/2] Seeding engineering constraints …")
    try:
        from app.db.seed import seed_engineering_constraints

        await seed_engineering_constraints()
        print("  [SUCCESS] Engineering constraints seeded successfully.")
    except ImportError as exc:
        print(f"  [ERROR] Seed module not available: {exc}")
        print("    Make sure app/db/seed.py exists with seed_engineering_constraints().")
        return
    except Exception as exc:
        print(f"  [ERROR] Seeding failed: {exc}")
        return

    print("\n" + "=" * 60)
    print("  Setup complete!  You can now start the API with:")
    print("    uvicorn app.main:app --reload")
    print("=" * 60)


if __name__ == "__main__":
    asyncio.run(main())
