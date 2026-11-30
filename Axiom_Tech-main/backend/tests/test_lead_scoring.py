"""Tests for ML lead qualification, 0-100 scoring, SHAP explainability, and API endpoint."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.lead import Lead
from ml.explain import explain_lead_score
from ml.predict_scoring import predict_lead_score


def _create_lead(client: TestClient, **overrides: object) -> dict:
    payload = {
        "first_name": "Elena",
        "last_name": "Vance",
        "email": "elena.vance@example.com",
        "phone": "+1-617-555-0199",
    }
    payload.update(overrides)
    response = client.post("/api/leads", json=payload)
    assert response.status_code == 201
    return response.json()


def test_predict_and_explain_return_valid_structure() -> None:
    high_intent_lead = {
        "organization_type": "biotech",
        "organization_size": "large",
        "geography": "US",
        "therapeutic_area": "Oncology",
        "product_interest": "OncoTarget Assay",
        "product_category": "Biologics",
        "purchase_intent": "ready_to_buy",
        "purchase_timeline": "immediate",
        "engagement_score": 88.0,
        "website_visits": 14,
        "webinar_attendance": 2,
        "demo_request": 1,
        "quotation_request": 1,
        "previous_interactions": 8,
        "days_since_last_contact": 2,
        "estimated_opportunity_value": 520000.0,
        "lead_source": "referral",
        "consent_status": "full_consent",
    }
    low_intent_lead = {
        "organization_type": "clinic",
        "organization_size": "small",
        "geography": "BR",
        "therapeutic_area": "Dermatology",
        "purchase_intent": "exploring",
        "purchase_timeline": "exploratory",
        "engagement_score": 12.0,
        "website_visits": 1,
        "webinar_attendance": 0,
        "demo_request": 0,
        "quotation_request": 0,
        "previous_interactions": 1,
        "days_since_last_contact": 95,
        "estimated_opportunity_value": 25000.0,
        "lead_source": "cold_outreach",
        "consent_status": "no_consent",
    }

    pred_high = predict_lead_score(high_intent_lead)
    pred_low = predict_lead_score(low_intent_lead)

    assert 0.0 <= pred_high["score"] <= 100.0
    assert 0.0 <= pred_low["score"] <= 100.0
    assert pred_high["score"] > pred_low["score"]
    assert pred_high["qualification"] in {"LOW", "MEDIUM", "HIGH"}
    assert pred_low["qualification"] in {"LOW", "MEDIUM", "HIGH"}
    assert 0.0 <= pred_high["model_confidence"] <= 1.0

    explained = explain_lead_score(high_intent_lead)
    assert explained["score"] == pred_high["score"]
    assert explained["qualification"] == pred_high["qualification"]
    assert len(explained["top_positive_factors"]) > 0
    assert all(f["impact"] > 0 for f in explained["top_positive_factors"])
    assert all(f["impact"] < 0 for f in explained["top_negative_factors"])
    assert "Why" not in explained["summary"]
    assert str(explained["score"]) in explained["summary"]


def test_score_lead_endpoint_returns_explanation_and_persists_score(
    client: TestClient,
    db_session: Session,
) -> None:
    org = client.post(
        "/api/organizations",
        json={
            "name": "Helix Biopharma",
            "type": "biotech",
            "employee_count_range": "1001-5000",
            "headquarters_country": "US",
        },
    ).json()

    lead = _create_lead(
        client,
        organization_id=org["id"],
        country="US",
        source="referral",
        therapeutic_area="Oncology",
        purchase_intent="ready_to_buy",
        purchase_timeline="immediate",
        estimated_value=450000.0,
        consent_marketing=True,
        consent_data_processing=True,
        notes="Requested a product demo and formal quotation for Q1 rollout.",
    )
    lead_uuid = uuid.UUID(lead["id"])

    # Set engagement_score directly as ML/analytics populates it
    db_lead = db_session.query(Lead).filter(Lead.id == lead_uuid).one()
    db_lead.engagement_score = 84.0
    db_session.commit()

    response = client.post(f"/api/leads/{lead['id']}/score")
    assert response.status_code == 200
    data = response.json()

    assert data["lead_id"] == lead["id"]
    assert 0.0 <= data["score"] <= 100.0
    assert data["qualification"] in {"LOW", "MEDIUM", "HIGH"}
    assert 0.0 <= data["model_confidence"] <= 1.0
    assert isinstance(data["top_positive_factors"], list)
    assert isinstance(data["top_negative_factors"], list)
    assert len(data["top_positive_factors"]) > 0
    assert data["model_name"] in {"logistic_regression", "random_forest", "xgboost"}
    assert data["summary"]

    db_session.refresh(db_lead)
    assert db_lead.ai_qualification_score == data["score"]
    assert db_lead.ai_score_explanation is not None
    assert db_lead.ai_score_explanation["qualification"] == data["qualification"]
    assert db_lead.ai_conversion_probability is None


def test_score_lead_endpoint_returns_404_for_missing_lead(client: TestClient) -> None:
    missing_id = uuid.uuid4()
    response = client.post(f"/api/leads/{missing_id}/score")
    assert response.status_code == 404
