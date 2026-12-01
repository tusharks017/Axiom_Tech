"""Integration tests for PharmaLead AI core REST API endpoints."""

from __future__ import annotations

import uuid
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import (
    Assignment,
    Lead,
    Opportunity,
    Organization,
    Product,
    Representative,
    Territory,
    User,
)
from app.models.enums import (
    AssignmentMethod,
    OpportunityStage,
    OrganizationType,
    UserRole,
)


def _seed_reference_entities(db: Session) -> dict:
    territory = Territory(
        name="US Northeast",
        region="North America",
        countries=["US"],
    )
    user = User(
        email="rep1@pharmalead.ai",
        hashed_password="hashed-password-placeholder",
        full_name="Sarah Chen",
        role=UserRole.REPRESENTATIVE,
    )
    product = Product(
        name="OncoShield mAb Panel",
        category="Biologics",
        therapeutic_area="oncology",
        sku="PLM-ONCO-001",
    )
    db.add_all([territory, user, product])
    db.flush()

    rep = Representative(
        user_id=user.id,
        territory_id=territory.id,
        therapeutic_areas=["oncology", "immunology"],
        customer_segments=["pharma_manufacturer", "biotech"],
        specializations=["PD-L1 inhibitors"],
        max_active_leads=40,
        current_active_leads=5,
        is_available=True,
        avg_conversion_rate=0.28,
        avg_deal_size=450000.0,
        total_deals_closed=12,
        ytd_revenue=1800000.0,
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return {"territory": territory, "user": user, "rep": rep, "product": product}


def test_organization_crud_flow(client: TestClient) -> None:
    create_resp = client.post(
        "/api/organizations",
        json={
            "name": "Meridian Biopharma",
            "type": "pharma_manufacturer",
            "headquarters_country": "US",
            "headquarters_city": "Princeton",
        },
    )
    assert create_resp.status_code == 201
    org = create_resp.json()
    assert org["name"] == "Meridian Biopharma"
    assert org["type"] == "pharma_manufacturer"

    list_resp = client.get("/api/organizations?type=pharma_manufacturer&search=Meridian")
    assert list_resp.status_code == 200
    body = list_resp.json()
    assert body["total"] == 1
    assert body["items"][0]["id"] == org["id"]

    get_resp = client.get(f"/api/organizations/{org['id']}")
    assert get_resp.status_code == 200
    assert get_resp.json()["headquarters_city"] == "Princeton"


def test_lead_crud_and_ai_fields_stay_null(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_reference_entities(db_session)

    org_resp = client.post(
        "/api/organizations",
        json={"name": "Helix Therapeutics", "type": "biotech", "headquarters_country": "US"},
    )
    org_id = org_resp.json()["id"]

    lead_resp = client.post(
        "/api/leads",
        json={
            "first_name": "David",
            "last_name": "Kim",
            "email": "d.kim@helix.example.com",
            "job_title": "VP Oncology",
            "organization_id": org_id,
            "country": "US",
            "source": "conference",
            "priority": "high",
            "therapeutic_area": "oncology",
            "estimated_value": 500000,
            "consent_marketing": True,
            "consent_data_processing": True,
            "product_ids": [str(refs["product"].id)],
        },
    )
    assert lead_resp.status_code == 201
    lead = lead_resp.json()
    assert lead["status"] == "new"
    assert lead["ai_qualification_score"] is None
    assert lead["ai_conversion_probability"] is None
    assert lead["ai_score_explanation"] is None
    assert lead["ai_recommended_actions"] is None
    assert lead["organization"]["name"] == "Helix Therapeutics"
    assert len(lead["products"]) == 1

    list_resp = client.get(
        "/api/leads?priority=high&therapeutic_area=oncology&sort_by=estimated_value&sort_order=desc"
    )
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 1
    assert list_resp.json()["items"][0]["organization_name"] == "Helix Therapeutics"

    update_resp = client.put(
        f"/api/leads/{lead['id']}",
        json={"status": "qualified", "estimated_value": 650000},
    )
    assert update_resp.status_code == 200
    assert update_resp.json()["status"] == "qualified"
    assert update_resp.json()["estimated_value"] == 650000

    del_resp = client.delete(f"/api/leads/{lead['id']}")
    assert del_resp.status_code == 200

    missing_resp = client.get(f"/api/leads/{lead['id']}")
    assert missing_resp.status_code == 404
    assert missing_resp.json()["error"]["code"] == "NOT_FOUND"


def test_interactions_representatives_opportunities_and_analytics(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_reference_entities(db_session)

    # Create lead
    lead_resp = client.post(
        "/api/leads",
        json={
            "first_name": "Meera",
            "last_name": "Patel",
            "email": "m.patel@apollo.example.com",
            "country": "IN",
            "source": "referral",
            "therapeutic_area": "oncology",
            "estimated_value": 1200000,
        },
    )
    assert lead_resp.status_code == 201
    lead_id = lead_resp.json()["id"]

    # Log interaction
    inter_resp = client.post(
        f"/api/leads/{lead_id}/interactions",
        json={
            "representative_id": str(refs["rep"].id),
            "interaction_type": "demo",
            "direction": "outbound",
            "subject": "Product Demo",
            "outcome": "Requested proposal",
            "duration_minutes": 45,
        },
    )
    assert inter_resp.status_code == 201
    assert inter_resp.json()["sentiment_score"] is None

    inter_list = client.get(f"/api/leads/{lead_id}/interactions")
    assert inter_list.status_code == 200
    assert inter_list.json()["total"] == 1

    # Representatives endpoints
    rep_list = client.get("/api/representatives?therapeutic_area=oncology&is_available=true")
    assert rep_list.status_code == 200
    assert rep_list.json()["total"] == 1
    assert rep_list.json()["items"][0]["full_name"] == "Sarah Chen"

    rep_detail = client.get(f"/api/representatives/{refs['rep'].id}")
    assert rep_detail.status_code == 200
    assert rep_detail.json()["territory"]["name"] == "US Northeast"

    # Seed an opportunity directly (read endpoints tested)
    opp = Opportunity(
        lead_id=uuid.UUID(lead_id),
        representative_id=refs["rep"].id,
        title="Apollo Oncology Pilot",
        stage=OpportunityStage.PROPOSAL,
        value=900000.0,
        probability=0.6,
        expected_close_date=date.today() + timedelta(days=30),
    )
    db_session.add(opp)
    db_session.commit()
    db_session.refresh(opp)

    opp_list = client.get("/api/opportunities?stage=proposal&min_value=500000")
    assert opp_list.status_code == 200
    assert opp_list.json()["total"] == 1
    assert opp_list.json()["items"][0]["representative_name"] == "Sarah Chen"

    opp_detail = client.get(f"/api/opportunities/{opp.id}")
    assert opp_detail.status_code == 200
    assert opp_detail.json()["title"] == "Apollo Oncology Pilot"

    # Analytics overview
    analytics_resp = client.get("/api/analytics/overview")
    assert analytics_resp.status_code == 200
    analytics = analytics_resp.json()
    assert analytics["total_leads"] == 1
    assert analytics["total_representatives"] == 1
    assert analytics["total_opportunities"] == 1
    assert analytics["total_interactions"] == 1
    assert analytics["total_pipeline_value"] == 900000.0
    assert analytics["avg_ai_qualification_score"] is None
    assert analytics["avg_ai_conversion_probability"] is None


def test_closing_opportunity_releases_workload_and_updates_deal_metrics(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_reference_entities(db_session)
    refs["rep"].current_active_leads = 1

    lead_resp = client.post(
        "/api/leads",
        json={
            "first_name": "Nikhil",
            "last_name": "Rao",
            "email": "nikhil.rao@apollo.example.com",
            "country": "IN",
            "source": "referral",
            "estimated_value": 900000,
        },
    )
    assert lead_resp.status_code == 201
    lead_id = uuid.UUID(lead_resp.json()["id"])
    lead = db_session.query(Lead).filter(Lead.id == lead_id).one()
    lead.assigned_representative_id = refs["rep"].id
    assignment = Assignment(
        lead_id=lead_id,
        representative_id=refs["rep"].id,
        method=AssignmentMethod.MANUAL,
        is_active=True,
    )
    db_session.add(assignment)
    db_session.commit()

    create_resp = client.post(
        "/api/opportunities",
        json={
            "lead_id": str(lead_id),
            "representative_id": str(refs["rep"].id),
            "title": "Apollo Oncology Pilot",
            "stage": "proposal",
            "value": 900000,
        },
    )
    assert create_resp.status_code == 201
    opportunity_id = create_resp.json()["id"]

    close_resp = client.patch(
        f"/api/opportunities/{opportunity_id}",
        json={"stage": "closed_won"},
    )
    assert close_resp.status_code == 200
    db_session.refresh(refs["rep"])
    db_session.refresh(assignment)
    assert client.get(f"/api/representatives/{refs['rep'].id}/workload").json()["active_leads"] == 0
    assert refs["rep"].total_deals_closed == 13
    assert refs["rep"].ytd_revenue == 2700000.0
    assert assignment.is_active is False

    # Repeating the same update must not decrement or increment anything twice.
    repeat_resp = client.patch(
        f"/api/opportunities/{opportunity_id}",
        json={"stage": "closed_won"},
    )
    assert repeat_resp.status_code == 200
    db_session.refresh(refs["rep"])
    assert refs["rep"].total_deals_closed == 13
    assert refs["rep"].ytd_revenue == 2700000.0

    reopen_resp = client.patch(
        f"/api/opportunities/{opportunity_id}",
        json={"stage": "negotiation"},
    )
    assert reopen_resp.status_code == 200
    db_session.refresh(refs["rep"])
    db_session.refresh(assignment)
    assert client.get(f"/api/representatives/{refs['rep'].id}/workload").json()["active_leads"] == 1
    assert refs["rep"].total_deals_closed == 12
    assert refs["rep"].ytd_revenue == 1800000.0
    assert assignment.is_active is True


def test_not_found_and_validation_error_format(client: TestClient) -> None:
    missing = client.get(f"/api/organizations/{uuid.uuid4()}")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "NOT_FOUND"

    invalid = client.post("/api/leads", json={"first_name": "", "email": "not-an-email"})
    assert invalid.status_code == 422
    assert invalid.json()["error"]["code"] == "VALIDATION_ERROR"
