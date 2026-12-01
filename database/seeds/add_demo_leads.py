"""Append deterministic demo leads without deleting existing data.

Usage from the repository root::

    python -m database.seeds.add_demo_leads --count 100

The generated high/critical-priority leads are intentionally unassigned so
they can be demonstrated with the Smart Representative Assignment flow.
"""

from __future__ import annotations

import argparse
import pathlib
import random
import sys
from datetime import datetime, timedelta, timezone

ROOT_DIR = pathlib.Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT_DIR / "backend"))

from app.core.database import Base, SessionLocal, ensure_sqlite_schema, engine  # noqa: E402
from app.models import Lead, Organization, Product  # noqa: E402
from app.models.enums import (  # noqa: E402
    LeadPriority,
    LeadSource,
    LeadStatus,
    PurchaseIntent,
    PurchaseTimeline,
)


FIRST_NAMES = [
    "Aarav", "Ananya", "Arjun", "Diya", "Ethan", "Fatima", "Grace",
    "Hannah", "Ishaan", "Jia", "Kiran", "Liam", "Maya", "Noah",
    "Olivia", "Priya", "Rahul", "Sara", "Vikram", "Zoya",
]
LAST_NAMES = [
    "Bennett", "Chandra", "Das", "Fernandez", "Gupta", "Iyer", "Khan",
    "Lee", "Mehta", "Nair", "Patel", "Rao", "Sharma", "Singh", "Wilson",
]
JOB_TITLES = [
    "Director of Clinical Research",
    "Head of Procurement",
    "VP Commercial Operations",
    "Principal Investigator",
    "Medical Affairs Lead",
]
SOURCES = list(LeadSource)
INTENTS = list(PurchaseIntent)
TIMELINES = list(PurchaseTimeline)


def add_demo_leads(count: int, seed: int = 42) -> int:
    if count < 1:
        raise ValueError("count must be at least 1")

    Base.metadata.create_all(bind=engine)
    ensure_sqlite_schema()
    db = SessionLocal()
    try:
        organizations = db.query(Organization).order_by(Organization.id).all()
        products = db.query(Product).filter(Product.is_active.is_(True)).order_by(Product.id).all()
        if not organizations or not products:
            raise RuntimeError(
                "Seed organizations and products first with database.seeds.seed_data "
                "or database.seeds.seed_synthetic_data."
            )

        rng = random.Random(seed)
        now = datetime.now(timezone.utc)
        existing_emails = {
            row[0]
            for row in db.query(Lead.email)
            .filter(Lead.email.like("demo.assignment.%@pharmalead.example"))
            .all()
        }
        leads: list[Lead] = []
        for index in range(1, count + 1):
            email = f"demo.assignment.{seed}.{index}@pharmalead.example"
            if email in existing_emails:
                continue
            organization = organizations[(index - 1) % len(organizations)]
            product = products[(index - 1) % len(products)]
            priority = rng.choices(
                [LeadPriority.CRITICAL, LeadPriority.HIGH, LeadPriority.MEDIUM, LeadPriority.LOW],
                weights=[10, 35, 35, 20],
                k=1,
            )[0]
            score = round(rng.uniform(55, 98), 1)
            lead = Lead(
                first_name=rng.choice(FIRST_NAMES),
                last_name=rng.choice(LAST_NAMES),
                email=email,
                phone=f"+1-555-{rng.randint(100, 999)}-{rng.randint(1000, 9999)}",
                job_title=rng.choice(JOB_TITLES),
                department="Commercial Operations",
                organization_id=organization.id,
                country=organization.headquarters_country,
                state=organization.headquarters_state,
                city=organization.headquarters_city,
                source=rng.choice(SOURCES),
                status=rng.choice([LeadStatus.NEW, LeadStatus.QUALIFIED, LeadStatus.SCORED]),
                priority=priority,
                therapeutic_area=product.therapeutic_area,
                purchase_intent=rng.choice(INTENTS),
                purchase_timeline=rng.choice(TIMELINES),
                estimated_value=round(rng.uniform(75_000, 2_500_000), 2),
                engagement_score=score,
                ai_qualification_score=score,
                ai_conversion_probability=round(rng.uniform(0.25, 0.95), 3),
                consent_marketing=True,
                consent_data_processing=True,
                consent_date=now - timedelta(days=rng.randint(1, 45)),
                notes="Generated demo lead for Smart Representative Assignment.",
            )
            lead.products.append(product)
            leads.append(lead)

        db.add_all(leads)
        db.commit()
        return len(leads)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()


def main() -> None:
    parser = argparse.ArgumentParser(description="Append demo leads to PharmaLead AI.")
    parser.add_argument("--count", type=int, default=100, help="Number of leads to add")
    parser.add_argument("--seed", type=int, default=42, help="Deterministic data seed")
    args = parser.parse_args()
    added = add_demo_leads(args.count, args.seed)
    print(f"Added {added} demo leads (requested {args.count}).")


if __name__ == "__main__":
    main()
