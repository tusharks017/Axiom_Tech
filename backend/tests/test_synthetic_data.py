"""Tests for Phase 4 synthetic dataset generation, validation, EDA, and DB seeding."""

from __future__ import annotations

import pathlib
import sys

import pandas as pd
from sqlalchemy import create_engine, event
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.ext.compiler import compiles
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.core.database import Base  # noqa: E402
from app.models import (  # noqa: E402
    Assignment,
    Lead,
    LeadInteraction,
    Opportunity,
    Organization,
    Product,
    Representative,
    Territory,
    User,
)
from database.seeds.seed_synthetic_data import seed_synthetic  # noqa: E402
from ml.pipelines.eda_synthetic_data import run_eda  # noqa: E402
from ml.pipelines.synthetic_data_generator import generate_dataset  # noqa: E402
from ml.pipelines.validate_synthetic_data import validate_dataset  # noqa: E402


@compiles(JSONB, "sqlite")
def _compile_jsonb_sqlite(_type, _compiler, **_kw) -> str:
    return "JSON"


@compiles(PG_UUID, "sqlite")
def _compile_uuid_sqlite(_type, _compiler, **_kw) -> str:
    return "CHAR(36)"


def _create_sqlite_session():
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    @event.listens_for(engine, "connect")
    def _enable_sqlite_fks(dbapi_conn, _conn_rec) -> None:
        cursor = dbapi_conn.cursor()
        cursor.execute("PRAGMA foreign_keys=ON")
        cursor.close()

    @event.listens_for(Base.metadata, "before_create")
    def _strip_pg_defaults(target, connection, **_kw) -> None:
        if connection.dialect.name != "sqlite":
            return
        for table in target.tables.values():
            for col in table.columns:
                if col.server_default is not None and "gen_random_uuid" in str(
                    getattr(col.server_default, "arg", "")
                ):
                    col.server_default = None

    Base.metadata.create_all(bind=engine)
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    return SessionLocal(), engine


def test_reproducible_generation_and_validation(tmp_path: pathlib.Path) -> None:
    dir1 = tmp_path / "run1"
    dir2 = tmp_path / "run2"

    t1 = generate_dataset(seed=123, num_leads=250, num_orgs=30, num_reps=8, output_dir=dir1)
    t2 = generate_dataset(seed=123, num_leads=250, num_orgs=30, num_reps=8, output_dir=dir2)

    pd.testing.assert_frame_equal(t1["leads"], t2["leads"])
    pd.testing.assert_frame_equal(t1["ml_leads_features"], t2["ml_leads_features"])

    val = validate_dataset(dir1)
    assert val["passed"] is True, f"Validation errors: {val['errors']}"

    eda = run_eda(dir1)
    assert eda["entity_counts"]["leads_total"] == 250
    assert 0.08 <= eda["overall_conversion_rate"] <= 0.45
    assert eda["correlations_with_conversion"]["engagement_score"] > 0.10


def test_seed_synthetic_into_orm_schema(tmp_path: pathlib.Path) -> None:
    data_dir = tmp_path / "seed_data"
    generate_dataset(seed=99, num_leads=120, num_orgs=20, num_reps=6, output_dir=data_dir)

    db, engine = _create_sqlite_session()
    try:
        counts = seed_synthetic(db, data_dir=data_dir, reset=False, batch_size=50)
        assert counts["leads"] == 120
        assert db.query(Territory).count() == counts["territories"]
        assert db.query(User).count() == counts["users"]
        assert db.query(Representative).count() == counts["representatives"]
        assert db.query(Product).count() == counts["products"]
        assert db.query(Organization).count() == counts["organizations"]
        assert db.query(Lead).count() == counts["leads"]
        assert db.query(LeadInteraction).count() == counts["lead_interactions"]
        assert db.query(Assignment).count() == counts["assignments"]
        assert db.query(Opportunity).count() == counts["opportunities"]

        sample_lead = db.query(Lead).first()
        assert sample_lead is not None
        assert sample_lead.ai_qualification_score is None
        assert sample_lead.ai_conversion_probability is None
    finally:
        db.close()
        Base.metadata.drop_all(bind=engine)

