"""Seed PostgreSQL with the validated Phase 4 synthetic dataset.

Reads the generated CSV files from ``ml/data`` (or a custom directory),
validates all foreign keys and constraints first, and bulk-inserts records
into the existing PharmaLead AI SQLAlchemy models without altering schema.

Usage (from project root):
    python -m database.seeds.seed_synthetic_data --data-dir ml/data
    python -m database.seeds.seed_synthetic_data --data-dir ml/data --reset
"""

from __future__ import annotations

import argparse
import json
import pathlib
import sys
import uuid
from datetime import date, datetime
from typing import Any

import pandas as pd
from sqlalchemy import insert
from sqlalchemy.orm import Session

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR))
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.core.database import SessionLocal  # noqa: E402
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
    lead_products,
)
from app.models.enums import (  # noqa: E402
    AssignmentMethod,
    InteractionDirection,
    InteractionType,
    LeadPriority,
    LeadSource,
    LeadStatus,
    OpportunityStage,
    OrganizationType,
    PurchaseIntent,
    PurchaseTimeline,
    UserRole,
)
from ml.pipelines.validate_synthetic_data import validate_dataset  # noqa: E402


def _clean_none(val: Any) -> Any:
    if pd.isna(val):
        return None
    return val


def _to_uuid(val: Any) -> uuid.UUID | None:
    val = _clean_none(val)
    return uuid.UUID(str(val)) if val is not None else None


def _to_dt(val: Any) -> datetime | None:
    val = _clean_none(val)
    return datetime.fromisoformat(str(val)) if val is not None else None


def _to_date(val: Any) -> date | None:
    val = _clean_none(val)
    return date.fromisoformat(str(val)) if val is not None else None


def _to_json(val: Any) -> Any:
    val = _clean_none(val)
    if val is None:
        return None
    if isinstance(val, (list, dict)):
        return val
    return json.loads(str(val))


def _to_float(val: Any) -> float | None:
    val = _clean_none(val)
    return float(val) if val is not None else None


def _to_int(val: Any) -> int | None:
    val = _clean_none(val)
    return int(val) if val is not None else None


def _chunked_insert(db: Session, table_or_model: Any, rows: list[dict[str, Any]], batch_size: int = 1000) -> None:
    for start in range(0, len(rows), batch_size):
        batch = rows[start : start + batch_size]
        db.execute(insert(table_or_model), batch)


def reset_tables(db: Session) -> None:
    """Delete existing records in reverse foreign-key order."""
    db.query(Opportunity).delete()
    db.query(Assignment).delete()
    db.query(LeadInteraction).delete()
    db.execute(lead_products.delete())
    db.query(Lead).delete()
    db.query(Organization).delete()
    db.query(Product).delete()
    db.query(Representative).delete()
    db.query(User).delete()
    db.query(Territory).delete()
    db.flush()


def seed_synthetic(
    db: Session,
    data_dir: str | pathlib.Path = "ml/data",
    reset: bool = False,
    batch_size: int = 1000,
) -> dict[str, int]:
    """Validate and insert the synthetic dataset into the database."""
    validation = validate_dataset(data_dir)
    if not validation["passed"]:
        raise ValueError(f"Synthetic dataset validation failed: {validation['errors']}")

    base = pathlib.Path(data_dir)
    if reset:
        reset_tables(db)

    territories_df = pd.read_csv(base / "territories.csv")
    _chunked_insert(db, Territory, [
        {
            "id": _to_uuid(r["id"]),
            "name": r["name"],
            "region": r["region"],
            "countries": _to_json(r["countries"]),
            "description": _clean_none(r["description"]),
            "is_active": bool(r["is_active"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }
        for r in territories_df.to_dict(orient="records")
    ], batch_size)

    users_df = pd.read_csv(base / "users.csv")
    _chunked_insert(db, User, [
        {
            "id": _to_uuid(r["id"]),
            "email": r["email"],
            "hashed_password": r["hashed_password"],
            "full_name": r["full_name"],
            "role": UserRole(r["role"]),
            "is_active": bool(r["is_active"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }
        for r in users_df.to_dict(orient="records")
    ], batch_size)

    reps_df = pd.read_csv(base / "representatives.csv")
    _chunked_insert(db, Representative, [
        {
            "id": _to_uuid(r["id"]),
            "user_id": _to_uuid(r["user_id"]),
            "territory_id": _to_uuid(r["territory_id"]),
            "therapeutic_areas": _to_json(r["therapeutic_areas"]),
            "customer_segments": _to_json(r["customer_segments"]),
            "specializations": _to_json(r["specializations"]),
            "max_active_leads": int(r["max_active_leads"]),
            "current_active_leads": int(r["current_active_leads"]),
            "is_available": bool(r["is_available"]),
            "avg_conversion_rate": float(r["avg_conversion_rate"]),
            "avg_deal_size": float(r["avg_deal_size"]),
            "avg_response_time_hours": float(r["avg_response_time_hours"]),
            "total_deals_closed": int(r["total_deals_closed"]),
            "ytd_revenue": float(r["ytd_revenue"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }
        for r in reps_df.to_dict(orient="records")
    ], batch_size)

    products_df = pd.read_csv(base / "products.csv")
    _chunked_insert(db, Product, [
        {
            "id": _to_uuid(r["id"]),
            "name": r["name"],
            "category": _clean_none(r["category"]),
            "therapeutic_area": _clean_none(r["therapeutic_area"]),
            "description": _clean_none(r["description"]),
            "sku": _clean_none(r["sku"]),
            "is_active": bool(r["is_active"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }
        for r in products_df.to_dict(orient="records")
    ], batch_size)

    orgs_df = pd.read_csv(base / "organizations.csv")
    _chunked_insert(db, Organization, [
        {
            "id": _to_uuid(r["id"]),
            "name": r["name"],
            "type": OrganizationType(r["type"]),
            "website": _clean_none(r["website"]),
            "industry_segment": _clean_none(r["industry_segment"]),
            "employee_count_range": _clean_none(r["employee_count_range"]),
            "annual_revenue_range": _clean_none(r["annual_revenue_range"]),
            "headquarters_country": _clean_none(r["headquarters_country"]),
            "headquarters_state": _clean_none(r["headquarters_state"]),
            "headquarters_city": _clean_none(r["headquarters_city"]),
            "description": _clean_none(r["description"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }
        for r in orgs_df.to_dict(orient="records")
    ], batch_size)

    leads_df = pd.read_csv(base / "leads.csv")

    def _map_lead(r: dict[str, Any]) -> dict[str, Any]:
        pi = _clean_none(r["purchase_intent"])
        pt = _clean_none(r["purchase_timeline"])
        return {
            "id": _to_uuid(r["id"]),
            "first_name": r["first_name"],
            "last_name": r["last_name"],
            "email": r["email"],
            "phone": _clean_none(r["phone"]),
            "job_title": _clean_none(r["job_title"]),
            "department": _clean_none(r["department"]),
            "linkedin_url": _clean_none(r["linkedin_url"]),
            "organization_id": _to_uuid(r["organization_id"]),
            "country": _clean_none(r["country"]),
            "state": _clean_none(r["state"]),
            "city": _clean_none(r["city"]),
            "source": LeadSource(r["source"]),
            "status": LeadStatus(r["status"]),
            "priority": LeadPriority(r["priority"]),
            "therapeutic_area": _clean_none(r["therapeutic_area"]),
            "purchase_intent": PurchaseIntent(pi) if pi else None,
            "purchase_timeline": PurchaseTimeline(pt) if pt else None,
            "estimated_value": _to_float(r["estimated_value"]),
            "engagement_score": _to_float(r["engagement_score"]),
            "last_engagement_at": _to_dt(r["last_engagement_at"]),
            "ai_qualification_score": None,
            "ai_conversion_probability": None,
            "ai_score_explanation": None,
            "ai_recommended_actions": None,
            "consent_marketing": bool(r["consent_marketing"]),
            "consent_data_processing": bool(r["consent_data_processing"]),
            "consent_date": _to_dt(r["consent_date"]),
            "assigned_representative_id": _to_uuid(r["assigned_representative_id"]),
            "duplicate_of_id": _to_uuid(r["duplicate_of_id"]),
            "notes": _clean_none(r["notes"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }

    primary_leads = leads_df[leads_df["duplicate_of_id"].isna()].to_dict(orient="records")
    dup_leads = leads_df[leads_df["duplicate_of_id"].notna()].to_dict(orient="records")
    _chunked_insert(db, Lead, [_map_lead(r) for r in primary_leads], batch_size)
    _chunked_insert(db, Lead, [_map_lead(r) for r in dup_leads], batch_size)

    lp_df = pd.read_csv(base / "lead_products.csv")
    _chunked_insert(db, lead_products, [
        {"lead_id": _to_uuid(r["lead_id"]), "product_id": _to_uuid(r["product_id"])}
        for r in lp_df.to_dict(orient="records")
    ], batch_size)

    inter_df = pd.read_csv(base / "lead_interactions.csv")
    _chunked_insert(db, LeadInteraction, [
        {
            "id": _to_uuid(r["id"]),
            "lead_id": _to_uuid(r["lead_id"]),
            "representative_id": _to_uuid(r["representative_id"]),
            "interaction_type": InteractionType(r["interaction_type"]),
            "direction": InteractionDirection(r["direction"]),
            "subject": _clean_none(r["subject"]),
            "content": _clean_none(r["content"]),
            "outcome": _clean_none(r["outcome"]),
            "sentiment_score": _to_float(r["sentiment_score"]),
            "duration_minutes": _to_int(r["duration_minutes"]),
            "occurred_at": _to_dt(r["occurred_at"]),
            "created_at": _to_dt(r["created_at"]),
        }
        for r in inter_df.to_dict(orient="records")
    ], batch_size)

    assign_df = pd.read_csv(base / "assignments.csv")
    _chunked_insert(db, Assignment, [
        {
            "id": _to_uuid(r["id"]),
            "lead_id": _to_uuid(r["lead_id"]),
            "representative_id": _to_uuid(r["representative_id"]),
            "assigned_by_id": _to_uuid(r["assigned_by_id"]),
            "method": AssignmentMethod(r["method"]),
            "reason": _clean_none(r["reason"]),
            "ai_confidence_score": _to_float(r["ai_confidence_score"]),
            "is_active": bool(r["is_active"]),
            "created_at": _to_dt(r["created_at"]),
            "unassigned_at": _to_dt(r["unassigned_at"]),
        }
        for r in assign_df.to_dict(orient="records")
    ], batch_size)

    opp_df = pd.read_csv(base / "opportunities.csv")
    _chunked_insert(db, Opportunity, [
        {
            "id": _to_uuid(r["id"]),
            "lead_id": _to_uuid(r["lead_id"]),
            "representative_id": _to_uuid(r["representative_id"]),
            "title": r["title"],
            "stage": OpportunityStage(r["stage"]),
            "value": _to_float(r["value"]),
            "probability": _to_float(r["probability"]),
            "expected_close_date": _to_date(r["expected_close_date"]),
            "actual_close_date": _to_date(r["actual_close_date"]),
            "closed_at": _to_dt(r["closed_at"]),
            "notes": _clean_none(r["notes"]),
            "created_at": _to_dt(r["created_at"]),
            "updated_at": _to_dt(r["updated_at"]),
        }
        for r in opp_df.to_dict(orient="records")
    ], batch_size)

    db.commit()
    return {
        "territories": len(territories_df),
        "users": len(users_df),
        "representatives": len(reps_df),
        "products": len(products_df),
        "organizations": len(orgs_df),
        "leads": len(leads_df),
        "lead_products": len(lp_df),
        "lead_interactions": len(inter_df),
        "assignments": len(assign_df),
        "opportunities": len(opp_df),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Seed PostgreSQL with synthetic PharmaLead AI data.")
    parser.add_argument("--data-dir", type=str, default="ml/data", help="Directory containing generated CSVs")
    parser.add_argument("--reset", action="store_true", help="Clear existing records before seeding")
    parser.add_argument("--batch-size", type=int, default=1000, help="Bulk insert batch size")
    args = parser.parse_args()

    db = SessionLocal()
    try:
        counts = seed_synthetic(db, data_dir=args.data_dir, reset=args.reset, batch_size=args.batch_size)
        print("✓ Seeded synthetic dataset into database:")
        for tbl, cnt in counts.items():
            print(f"  - {tbl}: {cnt:,}")
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


if __name__ == "__main__":
    main()

