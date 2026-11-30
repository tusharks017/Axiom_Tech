"""Tests for ML conversion prediction, calibration, SHAP factors, and API endpoint."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.lead import Lead
from ml.predict_conversion import predict_conversion


def _create_lead(client: TestClient, **overrides: object) -> dict:
    payload = {
        "first_name": "Marcus",
        "last_name": "Chen",
        "email": "marcus.chen@example.com",
        "phone": "+1-650-555-0142",
    }
    payload.update(overrides)
    response = client.post("/api/leads", json=payload)
    assert response.status_code == 201
    return response.json()


def test_predict_conversion_output_and_risk_mapping() -> None:
    strong_lead = {
        "lead_score": 88.0,
        "engagement_score": 85.0,
        "website_visits": 15,
        "webinar_attendance": 2,
        "demo_request": 1,
        "quotation_request": 1,
        "previous_interactions": 8,
        "days_since_last_contact": 2,
        "estimated_opportunity_value": 420000.0,
        "interaction_frequency": 2.0,
        "avg_sentiment_score": 0.65,
        "inbound_interaction_ratio": 0.75,
        "avg_duration_minutes": 35.0,
        "high_touch_interaction_count": 4,
        "organization_type": "biotech",
        "organization_size": "large",
        "geography": "US",
        "therapeutic_area": "Oncology",
        "purchase_intent": "ready_to_buy",
        "purchase_timeline": "immediate",
        "lead_source": "referral",
        "consent_status": "full_consent",
    }
    weak_lead = {
        "lead_score": 18.0,
        "engagement_score": 14.0,
        "website_visits": 1,
        "webinar_attendance": 0,
        "demo_request": 0,
        "quotation_request": 0,
        "previous_interactions": 1,
        "days_since_last_contact": 110,
        "estimated_opportunity_value": 30000.0,
        "interaction_frequency": 0.1,
        "avg_sentiment_score": -0.35,
        "inbound_interaction_ratio": 0.0,
        "avg_duration_minutes": 5.0,
        "high_touch_interaction_count": 0,
        "organization_type": "clinic",
        "organization_size": "small",
        "geography": "BR",
        "therapeutic_area": "Dermatology",
        "purchase_intent": "exploring",
        "purchase_timeline": "exploratory",
        "lead_source": "cold_outreach",
        "consent_status": "no_consent",
    }

    res_strong = predict_conversion(strong_lead)
    res_weak = predict_conversion(weak_lead)

    assert 0.0 <= res_strong["conversion_probability"] <= 1.0
    assert 0.0 <= res_weak["conversion_probability"] <= 1.0
    assert res_strong["conversion_probability"] > res_weak["conversion_probability"]
    assert res_strong["conversion_percentage"] == round(
        res_strong["conversion_probability"] * 100.0, 2
    )
    assert res_strong["risk_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert res_weak["risk_level"] == "HIGH"
    assert len(res_strong["top_factors"]) > 0
    assert all(
        f["direction"] in {"positive", "negative"} for f in res_strong["top_factors"]
    )


def test_predict_conversion_endpoint_preserves_lead_score_and_persists_probability(
    client: TestClient,
    db_session: Session,
) -> None:
    org = client.post(
        "/api/organizations",
        json={
            "name": "Apex Genomics",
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
        estimated_value=380000.0,
        consent_marketing=True,
        consent_data_processing=True,
        notes="Requested product demo and formal quotation.",
    )
    lead_uuid = uuid.UUID(lead["id"])
    db_lead = db_session.query(Lead).filter(Lead.id == lead_uuid).one()
    db_lead.engagement_score = 80.0
    db_session.commit()

    # Step 1: Score lead first
    score_resp = client.post(f"/api/leads/{lead['id']}/score")
    assert score_resp.status_code == 200
    original_lead_score = score_resp.json()["score"]

    # Step 2: Predict conversion
    conv_resp = client.post(f"/api/leads/{lead['id']}/predict-conversion")
    assert conv_resp.status_code == 200
    data = conv_resp.json()

    assert data["lead_id"] == lead["id"]
    assert 0.0 <= data["conversion_probability"] <= 1.0
    assert 0.0 <= data["conversion_percentage"] <= 100.0
    assert data["risk_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert isinstance(data["top_factors"], list)
    assert len(data["top_factors"]) > 0

    db_session.refresh(db_lead)
    assert db_lead.ai_conversion_probability == data["conversion_probability"]
    assert db_lead.ai_qualification_score == original_lead_score


def test_predict_conversion_returns_404_for_missing_lead(client: TestClient) -> None:
    response = client.post(f"/api/leads/{uuid.uuid4()}/predict-conversion")
    assert response.status_code == 404
