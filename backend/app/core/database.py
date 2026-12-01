"""SQLAlchemy engine, session factory, and declarative Base."""

from pathlib import Path

from sqlalchemy import create_engine, event, inspect, text
from sqlalchemy.orm import DeclarativeBase, sessionmaker

from app.core.config import settings

_BACKEND_DIR = Path(__file__).resolve().parents[2]
_FALLBACK_SQLITE_URL = f"sqlite:///{(_BACKEND_DIR / 'pharmalead_dev.db').as_posix()}"


def _normalize_sqlite_url(url: str) -> str:
    """Anchor relative SQLite paths like sqlite:///./foo.db inside backend/."""
    prefix = "sqlite:///./"
    if url.startswith(prefix):
        rel = url[len(prefix) :]
        return f"sqlite:///{(_BACKEND_DIR / rel).as_posix()}"
    return url


def _make_engine(url: str):
    """Create an engine appropriate for the given URL dialect."""
    if url.startswith("sqlite"):
        resolved_url = _normalize_sqlite_url(url)
        eng = create_engine(
            resolved_url,
            connect_args={"check_same_thread": False},
            echo=settings.DEBUG,
        )

        # Enable WAL mode + foreign keys for SQLite
        @event.listens_for(eng, "connect")
        def _sqlite_pragmas(dbapi_conn, _rec):
            cur = dbapi_conn.cursor()
            cur.execute("PRAGMA foreign_keys=ON")
            cur.execute("PRAGMA journal_mode=WAL")
            cur.close()

        return eng
    return create_engine(
        url,
        pool_size=10,
        max_overflow=20,
        pool_pre_ping=True,
        echo=settings.DEBUG,
    )


try:
    engine = _make_engine(settings.DATABASE_URL)
except Exception:  # pragma: no cover
    # Fallback: SQLite file-based DB if the configured driver is missing.
    engine = _make_engine(_FALLBACK_SQLITE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)


class Base(DeclarativeBase):
    """Shared declarative base for all ORM models."""


def get_db():
    """FastAPI dependency — yields a DB session and auto-closes it."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def ensure_sqlite_schema() -> None:
    """Apply additive dev migrations for the file-based SQLite database."""
    if engine.dialect.name != "sqlite":
        return
    inspector = inspect(engine)
    if "representatives" not in inspector.get_table_names():
        return
    columns = {column["name"] for column in inspector.get_columns("representatives")}
    additions = {
        "availability_status": "VARCHAR(20) NOT NULL DEFAULT 'AVAILABLE'",
        "leave_start_date": "DATE",
        "leave_end_date": "DATE",
    }
    with engine.begin() as connection:
        for name, definition in additions.items():
            if name not in columns:
                connection.execute(
                    text(f"ALTER TABLE representatives ADD COLUMN {name} {definition}")
                )
