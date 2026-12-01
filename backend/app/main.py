"""PharmaLead AI — FastAPI application entry point."""

import sys
from contextlib import asynccontextmanager
from pathlib import Path

# Allow running directly via `python app/main.py` or `python backend/app/main.py`.
_BACKEND_DIR = Path(__file__).resolve().parents[1]
if str(_BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(_BACKEND_DIR))

from fastapi import FastAPI  # noqa: E402
from fastapi.middleware.cors import CORSMiddleware  # noqa: E402

from app.api import api_router  # noqa: E402
from app.core.config import settings  # noqa: E402
from app.core.database import Base, engine, ensure_sqlite_schema  # noqa: E402
from app.core.exceptions import register_exception_handlers  # noqa: E402


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Initialize SQLite schema automatically in local/dev SQLite mode."""
    if engine.dialect.name == "sqlite":
        import app.models  # noqa: F401

        Base.metadata.create_all(bind=engine)
        ensure_sqlite_schema()
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    description="AI-powered lead management and sales intelligence for Life Sciences & Pharma",
    docs_url="/api/docs",
    redoc_url="/api/redoc",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

# ---------------------------------------------------------------------------
# CORS — allow local Vite dev server
# ---------------------------------------------------------------------------
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Global exception handlers
# ---------------------------------------------------------------------------
register_exception_handlers(app)

# ---------------------------------------------------------------------------
# API routers
# ---------------------------------------------------------------------------
app.include_router(api_router, prefix="/api")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.DEBUG,
        app_dir=str(_BACKEND_DIR),
    )
