"""Seed the database with realistic sample data.

Usage (from project root D:\\pharmalead-ai):
    python -m database.seeds.seed_data

Requires the tables to exist (run init_db or alembic upgrade head first).
"""

from __future__ import annotations

import hashlib
import uuid
from datetime import date, datetime, timedelta, timezone

from sqlalchemy.orm import Session

# ── Bootstrap path so `app` is importable when run from repo root
import sys, pathlib  # noqa: E401,E402
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[2] / "backend"))

from app.core.database import SessionLocal  # noqa: E402
from app.models import (  # noqa: E402
    Assignment,
    AuditLog,
    Lead,
    LeadInteraction,
    Opportunity,
    Organization,
    Product,
    Representative,
    Territory,
    User,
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
    RepresentativeAvailabilityStatus,
)


def _hash(pw: str) -> str:
    """Toy hash — replace with bcrypt/passlib in production."""
    return hashlib.sha256(pw.encode()).hexdigest()


NOW = datetime.now(timezone.utc)


def seed(db: Session) -> None:
    # ── Territories ──────────────────────────────────────────────────────
    t_northeast = Territory(name="US Northeast", region="North America", countries=["US"])
    t_west = Territory(name="US West", region="North America", countries=["US"])
    t_europe = Territory(name="EMEA Central", region="EMEA", countries=["DE", "FR", "GB", "CH"])
    t_apac = Territory(name="APAC South", region="Asia Pacific", countries=["IN", "SG", "AU"])
    db.add_all([t_northeast, t_west, t_europe, t_apac])
    db.flush()

    # ── Users ────────────────────────────────────────────────────────────
    admin = User(
        email="admin@pharmalead.ai",
        hashed_password=_hash("Admin@1234"),
        full_name="Priya Sharma",
        role=UserRole.ADMIN,
    )
    manager = User(
        email="manager@pharmalead.ai",
        hashed_password=_hash("Manager@1234"),
        full_name="Raj Mehta",
        role=UserRole.MANAGER,
    )
    rep1_user = User(
        email="sarah.chen@pharmalead.ai",
        hashed_password=_hash("Rep@12345"),
        full_name="Sarah Chen",
        role=UserRole.REPRESENTATIVE,
    )
    rep2_user = User(
        email="james.wilson@pharmalead.ai",
        hashed_password=_hash("Rep@12345"),
        full_name="James Wilson",
        role=UserRole.REPRESENTATIVE,
    )
    rep3_user = User(
        email="anna.mueller@pharmalead.ai",
        hashed_password=_hash("Rep@12345"),
        full_name="Anna Müller",
        role=UserRole.REPRESENTATIVE,
    )
    rep4_user = User(
        email="rahul.kumar@pharmalead.ai",
        hashed_password=_hash("Rep@12345"),
        full_name="Rahul Kumar",
        role=UserRole.REPRESENTATIVE,
    )
    rep5_user = User(
        email="anita.rao@pharmalead.ai",
        hashed_password=_hash("Rep@12345"),
        full_name="Anita Rao",
        role=UserRole.REPRESENTATIVE,
    )
    db.add_all([admin, manager, rep1_user, rep2_user, rep3_user, rep4_user, rep5_user])
    db.flush()

    # ── Representatives ──────────────────────────────────────────────────
    rep1 = Representative(
        user_id=rep1_user.id,
        territory_id=t_northeast.id,
        therapeutic_areas=["oncology", "immunology"],
        customer_segments=["pharma_manufacturer", "biotech"],
        specializations=["PD-L1 inhibitors", "CAR-T"],
        max_active_leads=40,
        current_active_leads=12,
        avg_conversion_rate=0.28,
        avg_deal_size=450_000,
        avg_response_time_hours=2.5,
        total_deals_closed=34,
        ytd_revenue=4_200_000,
    )
    rep2 = Representative(
        user_id=rep2_user.id,
        territory_id=t_west.id,
        therapeutic_areas=["cardiology", "neurology"],
        customer_segments=["hospital", "clinic"],
        specializations=["anticoagulants", "CNS drugs"],
        max_active_leads=50,
        current_active_leads=22,
        avg_conversion_rate=0.22,
        avg_deal_size=320_000,
        avg_response_time_hours=3.1,
        total_deals_closed=27,
        ytd_revenue=2_900_000,
    )
    rep3 = Representative(
        user_id=rep3_user.id,
        territory_id=t_europe.id,
        therapeutic_areas=["oncology", "rare_diseases"],
        customer_segments=["pharma_manufacturer", "research_institute"],
        specializations=["gene therapy", "biologics"],
        max_active_leads=35,
        current_active_leads=8,
        avg_conversion_rate=0.35,
        avg_deal_size=620_000,
        avg_response_time_hours=1.8,
        total_deals_closed=19,
        ytd_revenue=5_100_000,
    )
    rep4 = Representative(
        user_id=rep4_user.id,
        territory_id=t_apac.id,
        therapeutic_areas=["cardiology", "oncology"],
        customer_segments=["hospital", "clinic"],
        specializations=["CardioFlow Diagnostic Kit"],
        max_active_leads=35,
        current_active_leads=9,
        is_available=False,
        availability_status=RepresentativeAvailabilityStatus.ON_LEAVE,
        leave_start_date=(NOW - timedelta(days=2)).date(),
        leave_end_date=(NOW + timedelta(days=12)).date(),
        avg_conversion_rate=0.26,
        total_deals_closed=21,
    )
    rep5 = Representative(
        user_id=rep5_user.id,
        territory_id=t_west.id,
        therapeutic_areas=["neurology", "rare_diseases"],
        customer_segments=["distributor", "hospital"],
        specializations=["NeuroPath AI Suite"],
        max_active_leads=35,
        current_active_leads=7,
        is_available=False,
        availability_status=RepresentativeAvailabilityStatus.ON_LEAVE,
        leave_start_date=(NOW - timedelta(days=1)).date(),
        leave_end_date=(NOW + timedelta(days=8)).date(),
        avg_conversion_rate=0.24,
        total_deals_closed=17,
    )
    db.add_all([rep1, rep2, rep3, rep4, rep5])
    db.flush()

    # ── Products ─────────────────────────────────────────────────────────
    prod_onco = Product(
        name="OncoShield mAb Panel",
        category="Biologics",
        therapeutic_area="oncology",
        description="Monoclonal antibody panel for solid tumour profiling",
        sku="PLM-ONCO-001",
    )
    prod_cardio = Product(
        name="CardioFlow Diagnostic Kit",
        category="Diagnostics",
        therapeutic_area="cardiology",
        description="Point-of-care cardiac biomarker assay",
        sku="PLM-CARD-001",
    )
    prod_neuro = Product(
        name="NeuroPath AI Suite",
        category="Software",
        therapeutic_area="neurology",
        description="AI-assisted neuropathology image analysis platform",
        sku="PLM-NEUR-001",
    )
    prod_gene = Product(
        name="GeneVec Delivery System",
        category="Gene Therapy",
        therapeutic_area="rare_diseases",
        description="AAV-based gene delivery vector platform",
        sku="PLM-GENE-001",
    )
    db.add_all([prod_onco, prod_cardio, prod_neuro, prod_gene])
    db.flush()

    # ── Organizations ────────────────────────────────────────────────────
    org1 = Organization(
        name="Meridian Biopharma",
        type=OrganizationType.PHARMA_MANUFACTURER,
        website="https://meridianbio.example.com",
        industry_segment="Pharmaceutical Manufacturing",
        employee_count_range="5001-10000",
        annual_revenue_range="$1B-$5B",
        headquarters_country="US",
        headquarters_state="New Jersey",
        headquarters_city="Princeton",
    )
    org2 = Organization(
        name="Helix Therapeutics",
        type=OrganizationType.BIOTECH,
        website="https://helixtherapeutics.example.com",
        industry_segment="Biotechnology R&D",
        employee_count_range="201-500",
        annual_revenue_range="$50M-$100M",
        headquarters_country="US",
        headquarters_state="California",
        headquarters_city="San Francisco",
    )
    org3 = Organization(
        name="Charité Research Institute",
        type=OrganizationType.RESEARCH_INSTITUTE,
        website="https://charite-research.example.de",
        industry_segment="Academic Research",
        employee_count_range="1001-5000",
        headquarters_country="DE",
        headquarters_city="Berlin",
    )
    org4 = Organization(
        name="Apollo Hospitals Group",
        type=OrganizationType.HOSPITAL,
        website="https://apollohospitals.example.com",
        industry_segment="Healthcare Delivery",
        employee_count_range="10001+",
        annual_revenue_range="$5B+",
        headquarters_country="IN",
        headquarters_state="Tamil Nadu",
        headquarters_city="Chennai",
    )
    db.add_all([org1, org2, org3, org4])
    db.flush()

    # ── Leads ────────────────────────────────────────────────────────────
    lead1 = Lead(
        first_name="David",
        last_name="Kim",
        email="d.kim@meridianbio.example.com",
        phone="+1-609-555-0147",
        job_title="VP Oncology Research",
        department="R&D",
        organization_id=org1.id,
        country="US",
        state="New Jersey",
        city="Princeton",
        source=LeadSource.CONFERENCE,
        status=LeadStatus.QUALIFIED,
        priority=LeadPriority.HIGH,
        therapeutic_area="oncology",
        purchase_intent=PurchaseIntent.EVALUATING,
        purchase_timeline=PurchaseTimeline.SHORT_TERM,
        estimated_value=750_000,
        engagement_score=82.5,
        ai_qualification_score=88.3,
        ai_conversion_probability=0.72,
        consent_marketing=True,
        consent_data_processing=True,
        consent_date=NOW - timedelta(days=15),
        assigned_representative_id=rep1.id,
    )
    lead1.products.extend([prod_onco])

    lead2 = Lead(
        first_name="Emily",
        last_name="Rodriguez",
        email="e.rodriguez@helixtherapeutics.example.com",
        phone="+1-415-555-0298",
        job_title="Director of Business Development",
        department="Commercial",
        organization_id=org2.id,
        country="US",
        state="California",
        city="San Francisco",
        source=LeadSource.WEBINAR,
        status=LeadStatus.NEW,
        priority=LeadPriority.MEDIUM,
        therapeutic_area="neurology",
        purchase_intent=PurchaseIntent.EXPLORING,
        purchase_timeline=PurchaseTimeline.MID_TERM,
        estimated_value=320_000,
        engagement_score=45.0,
        consent_marketing=True,
        consent_data_processing=True,
        consent_date=NOW - timedelta(days=3),
    )
    lead2.products.extend([prod_neuro])

    lead3 = Lead(
        first_name="Stefan",
        last_name="Braun",
        email="s.braun@charite-research.example.de",
        phone="+49-30-555-0184",
        job_title="Principal Investigator",
        department="Molecular Medicine",
        organization_id=org3.id,
        country="DE",
        city="Berlin",
        source=LeadSource.PUBLICATION,
        status=LeadStatus.ENRICHED,
        priority=LeadPriority.HIGH,
        therapeutic_area="rare_diseases",
        purchase_intent=PurchaseIntent.EVALUATING,
        purchase_timeline=PurchaseTimeline.SHORT_TERM,
        estimated_value=1_200_000,
        engagement_score=61.0,
        consent_marketing=True,
        consent_data_processing=True,
        consent_date=NOW - timedelta(days=8),
    )
    lead3.products.extend([prod_gene])

    lead4 = Lead(
        first_name="Meera",
        last_name="Patel",
        email="m.patel@apollohospitals.example.com",
        phone="+91-44-555-0372",
        job_title="Chief Medical Officer",
        department="Administration",
        organization_id=org4.id,
        country="IN",
        state="Tamil Nadu",
        city="Chennai",
        source=LeadSource.REFERRAL,
        status=LeadStatus.CONTACTED,
        priority=LeadPriority.CRITICAL,
        therapeutic_area="cardiology",
        purchase_intent=PurchaseIntent.READY_TO_BUY,
        purchase_timeline=PurchaseTimeline.IMMEDIATE,
        estimated_value=2_500_000,
        engagement_score=93.0,
        ai_qualification_score=95.1,
        ai_conversion_probability=0.89,
        consent_marketing=True,
        consent_data_processing=True,
        consent_date=NOW - timedelta(days=30),
        assigned_representative_id=rep2.id,
        notes="Urgent: hospital expanding cardiac wing, needs diagnostic kits for 12 locations.",
    )
    lead4.products.extend([prod_cardio])

    lead5 = Lead(
        first_name="David",
        last_name="Kim",
        email="d.kim@meridianbio.example.com",
        phone="+1-609-555-0147",
        job_title="VP Oncology Research",
        department="R&D",
        organization_id=org1.id,
        country="US",
        state="New Jersey",
        city="Princeton",
        source=LeadSource.WEBSITE,
        status=LeadStatus.NEW,
        priority=LeadPriority.MEDIUM,
        therapeutic_area="oncology",
        consent_marketing=True,
        consent_data_processing=True,
        consent_date=NOW - timedelta(days=2),
        duplicate_of_id=None,  # will be set after flush
    )

    db.add_all([lead1, lead2, lead3, lead4, lead5])
    db.flush()

    # Mark lead5 as duplicate of lead1
    lead5.duplicate_of_id = lead1.id
    lead5.status = LeadStatus.DISQUALIFIED

    # ── Lead Interactions ────────────────────────────────────────────────
    db.add_all([
        LeadInteraction(
            lead_id=lead1.id,
            representative_id=rep1.id,
            interaction_type=InteractionType.MEETING,
            direction=InteractionDirection.OUTBOUND,
            subject="ASCO Conference Introduction",
            content="Met at ASCO booth. Discussed OncoShield panel for their IO pipeline.",
            outcome="Scheduled product demo for next week",
            duration_minutes=25,
            occurred_at=NOW - timedelta(days=14),
        ),
        LeadInteraction(
            lead_id=lead1.id,
            representative_id=rep1.id,
            interaction_type=InteractionType.DEMO,
            direction=InteractionDirection.OUTBOUND,
            subject="OncoShield mAb Panel Demo",
            content="45-min virtual demo covering assay specifications and pricing tiers.",
            outcome="Positive. Requested proposal for 500-unit pilot",
            sentiment_score=0.85,
            duration_minutes=45,
            occurred_at=NOW - timedelta(days=7),
        ),
        LeadInteraction(
            lead_id=lead4.id,
            representative_id=rep2.id,
            interaction_type=InteractionType.CALL,
            direction=InteractionDirection.INBOUND,
            subject="Urgent procurement enquiry",
            content="CMO called directly about cardiac biomarker kits for new wing.",
            outcome="Sent pricing sheet; follow-up meeting Thursday",
            sentiment_score=0.92,
            duration_minutes=18,
            occurred_at=NOW - timedelta(days=5),
        ),
        LeadInteraction(
            lead_id=lead3.id,
            interaction_type=InteractionType.SYSTEM,
            direction=InteractionDirection.SYSTEM,
            subject="Lead enriched from publication data",
            content="Automatically enriched from PubMed publication (PMID 39012345).",
            occurred_at=NOW - timedelta(days=8),
        ),
    ])

    # ── Assignments ──────────────────────────────────────────────────────
    db.add_all([
        Assignment(
            lead_id=lead1.id,
            representative_id=rep1.id,
            assigned_by_id=manager.id,
            method=AssignmentMethod.AI_RECOMMENDED,
            reason="Territory match (US Northeast) + oncology expertise + highest conversion rate in segment",
            ai_confidence_score=0.91,
            is_active=True,
        ),
        Assignment(
            lead_id=lead4.id,
            representative_id=rep2.id,
            assigned_by_id=manager.id,
            method=AssignmentMethod.TERRITORY_MATCH,
            reason="Cardiology specialization; available capacity; covers APAC overflow",
            is_active=True,
        ),
    ])

    # ── Opportunities ────────────────────────────────────────────────────
    db.add_all([
        Opportunity(
            lead_id=lead1.id,
            representative_id=rep1.id,
            title="Meridian Biopharma — OncoShield Pilot (500 units)",
            stage=OpportunityStage.PROPOSAL,
            value=750_000,
            probability=0.65,
            expected_close_date=date.today() + timedelta(days=45),
        ),
        Opportunity(
            lead_id=lead4.id,
            representative_id=rep2.id,
            title="Apollo Hospitals — CardioFlow Diagnostic Rollout",
            stage=OpportunityStage.NEGOTIATION,
            value=2_500_000,
            probability=0.80,
            expected_close_date=date.today() + timedelta(days=20),
            notes="CFO approval pending. Legal reviewing MSA.",
        ),
    ])

    # ── Audit Logs ───────────────────────────────────────────────────────
    db.add_all([
        AuditLog(
            user_id=admin.id,
            action="user.created",
            entity_type="user",
            entity_id=rep1_user.id,
            new_values={"email": rep1_user.email, "role": "representative"},
        ),
        AuditLog(
            user_id=manager.id,
            action="lead.assigned",
            entity_type="lead",
            entity_id=lead1.id,
            new_values={
                "representative_id": str(rep1.id),
                "method": "ai_recommended",
            },
        ),
        AuditLog(
            action="lead.enriched",
            entity_type="lead",
            entity_id=lead3.id,
            new_values={"source": "publication", "enrichment": "pubmed"},
        ),
    ])

    db.commit()
    print(f"✓ Seeded: 4 territories, 5 users, 3 reps, 4 products, 4 orgs, 5 leads, "
          f"4 interactions, 2 assignments, 2 opportunities, 3 audit logs")


if __name__ == "__main__":
    db = SessionLocal()
    try:
        seed(db)
    except Exception:
        db.rollback()
        raise
    finally:
        db.close()
