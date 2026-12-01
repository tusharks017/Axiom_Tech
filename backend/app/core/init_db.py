"""Create all tables directly (dev convenience).

Usage:
    cd backend
    python -m app.core.init_db
"""

from app.core.database import Base, engine

# Import all models so they register with Base.metadata
import app.models  # noqa: F401


def init_db() -> None:
    """Create every table that doesn't already exist."""
    print("Creating tables …")
    Base.metadata.create_all(bind=engine)
    print("Done — all tables created.")


if __name__ == "__main__":
    init_db()
