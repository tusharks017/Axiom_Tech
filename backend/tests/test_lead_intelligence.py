"""Tests for lead enrichment and duplicate checks."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.enums import OrganizationType
from app.models.lead import Lead


def _create_lead(client: TestClient, **overrides: object) -> dict:
    payload = {
        "first_name": "Asha",
        "last_name": "Rao",
        "email": "asha.rao@example.com",
        "phone": "+1 (415) 555-0100",
    }
    payload.update(overrides)
    response = client.post("/api/leads", json=payload)
    assert response.status_code == 201
    return response.json()


def test_lead_enrichment_returns_structured_inferences(client: TestClient) -> None:
    organization = client.post(
        "/api/organizations",
        json={
            "name": "Northstar Biotech",
            "type": "biotech",
            "headquarters_country": "US",
        },
    ).json()
    lead = _create_lead(
        client,
        organization_id=organization["id"],
        city="Boston",
        country="US",
        notes="Our R&D team is evaluating an oncology product and requests pricing.",
        estimated_value=250000,
    )

    response = client.post(f"/api/leads/{lead['id']}/enrich")

    assert response.status_code == 200
    result = response.json()
    assert result["organization_name"] == "Northstar Biotech"
    assert result["organization_type"] == OrganizationType.BIOTECH.value
    assert result["location"] == "Boston, US"
    assert result["therapeutic_area"] == "oncology"
    assert result["department"] == "Research & Development"
    assert result["purchase_intent"] == "evaluating"
    assert result["business_potential"] == "high"
    assert "pricing_interest" in result["engagement_indicators"]


def test_duplicate_check_matches_normalized_phone_without_merging(
    client: TestClient, db_session: Session
) -> None:
    original = _create_lead(client)
    duplicate = _create_lead(
        client,
        first_name="Different",
        last_name="Contact",
        email="different@example.org",
        phone="14155550100",
    )

    response = client.post(f"/api/leads/{duplicate['id']}/duplicate-check")

    assert response.status_code == 200
    result = response.json()
    assert result["duplicate_detected"] is True
    assert result["matched_lead_id"] == original["id"]
    assert result["confidence"] >= 0.78
    assert "normalized_phone_match" in result["matching_reasons"]
    stored = db_session.query(Lead).filter(Lead.id == uuid.UUID(duplicate["id"])).one()
    assert stored.duplicate_of_id is None


def test_duplicate_check_does_not_match_unrelated_lead(client: TestClient) -> None:
    _create_lead(client)
    second = _create_lead(
        client,
        first_name="Mira",
        last_name="Shah",
        email="mira.shah@unrelated.org",
        phone="+44 20 7946 0958",
    )

    response = client.post(f"/api/leads/{second['id']}/duplicate-check")

    assert response.status_code == 200
    result = response.json()
    assert result["duplicate_detected"] is False
    assert result["matched_lead_id"] is None
    assert result["confidence"] < 0.78


def test_duplicate_check_combines_fuzzy_name_and_organization(
    client: TestClient,
) -> None:
    organization = client.post(
        "/api/organizations",
        json={"name": "Northstar Biotech", "type": "biotech"},
    ).json()
    _create_lead(
        client,
        organization_id=organization["id"],
        email="asha.rao@northstar.example.com",
        phone=None,
    )
    possible_duplicate = _create_lead(
        client,
        last_name="Ra",
        organization_id=organization["id"],
        email="asha.ra@northstar.example.com",
        phone=None,
    )

    response = client.post(
        f"/api/leads/{possible_duplicate['id']}/duplicate-check"
    )

    assert response.status_code == 200
    result = response.json()
    assert result["duplicate_detected"] is True
    assert "fuzzy_name_similarity:" in " ".join(result["matching_reasons"])
    assert "organization_similarity:" in " ".join(result["matching_reasons"])
