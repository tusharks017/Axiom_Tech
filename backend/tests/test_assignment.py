from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from datetime import date, timedelta

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.config import settings
from app.models import (
    Assignment,
    AuditLog,
    Lead,
    Organization,
    Product,
    Representative,
    Territory,
    User,
)
from app.models.enums import (
    LeadPriority,
    LeadSource,
    LeadStatus,
    OrganizationType,
    UserRole,
    RepresentativeAvailabilityStatus,
)


def _encode_jwt(payload: dict, secret: str) -> str:
    def encode_part(value: dict) -> str:
        raw = json.dumps(value, separators=(",", ":")).encode("utf-8")
        return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")

    header = encode_part({"alg": "HS256", "typ": "JWT"})
    body = encode_part(payload)
    signing_input = f"{header}.{body}".encode("ascii")
    signature = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    encoded_signature = base64.urlsafe_b64encode(signature).rstrip(b"=").decode("ascii")
    return f"{header}.{body}.{encoded_signature}"


def _seed_assignment_data(db: Session) -> dict:
    territory = Territory(
        name="Bengaluru",
        region="South India",
        countries=["IN"],
    )
    organization = Organization(
        name="Meridian Hospital",
        type=OrganizationType.HOSPITAL,
    )
    product = Product(
        name="OncoShield",
        category="Biologics",
        therapeutic_area="oncology",
    )
    priya_user = User(
        email="priya@pharmalead.example",
        hashed_password="test-hash",
        full_name="Priya Sharma",
        role=UserRole.REPRESENTATIVE,
    )
    other_user = User(
        email="other@pharmalead.example",
        hashed_password="test-hash",
        full_name="Alex Morgan",
        role=UserRole.REPRESENTATIVE,
    )
    manager = User(
        email="manager@pharmalead.example",
        hashed_password="test-hash",
        full_name="Team Manager",
        role=UserRole.MANAGER,
    )
    db.add_all([territory, organization, product, priya_user, other_user, manager])
    db.flush()

    lead = Lead(
        first_name="Asha",
        last_name="Rao",
        email="asha@meridian.example",
        country="IN",
        city="Bengaluru",
        therapeutic_area="oncology",
        source=LeadSource.REFERRAL,
        status=LeadStatus.QUALIFIED,
        priority=LeadPriority.HIGH,
        organization=organization,
        products=[product],
    )
    priya = Representative(
        user=priya_user,
        territory=territory,
        therapeutic_areas=["oncology"],
        customer_segments=["hospital"],
        specializations=["OncoShield"],
        max_active_leads=10,
        current_active_leads=1,
        is_available=True,
        avg_conversion_rate=0.3,
        total_deals_closed=20,
    )
    other = Representative(
        user=other_user,
        max_active_leads=10,
        current_active_leads=7,
        is_available=True,
    )
    db.add_all([lead, priya, other])
    db.flush()

    unavailable_user = User(
        email="unavailable@pharmalead.example",
        hashed_password="test-hash",
        full_name="Unavailable Rep",
        role=UserRole.REPRESENTATIVE,
    )
    db.add(unavailable_user)
    db.flush()
    unavailable_rep = Representative(
        user=unavailable_user,
        max_active_leads=10,
        current_active_leads=0,
        is_available=False,
    )
    db.add(unavailable_rep)
    db.commit()
    return {
        "lead": lead,
        "priya": priya,
        "other": other,
        "unavailable_rep": unavailable_rep,
        "manager": manager,
        "priya_user": priya_user,
    }


def test_recommendation_assignment_history_and_workload(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_assignment_data(db_session)
    lead_id = refs["lead"].id

    recommendation_response = client.post(
        f"/api/leads/{lead_id}/recommend-representative?top_n=2"
    )
    assert recommendation_response.status_code == 200
    recommendations = recommendation_response.json()["recommendations"]
    assert recommendations[0]["representative_name"] == "Priya Sharma"
    assert recommendations[0]["match_score"] > recommendations[1]["match_score"]
    assert recommendations[0]["score_breakdown"]["territory"] == 20
    assert recommendations[0]["score_breakdown"]["therapeutic_specialization"] == 25
    assert "Bengaluru territory match" in recommendations[0]["reasons"]
    assert "Hospital segment expertise" in recommendations[0]["reasons"]
    assert "Low current workload" in recommendations[0]["reasons"]
    assert all(
        item["representative_id"] != str(refs["unavailable_rep"].id)
        for item in recommendations
    )

    assignment_response = client.post(f"/api/leads/{lead_id}/assign", json={})
    assert assignment_response.status_code == 200
    assignment = assignment_response.json()
    assert assignment["representative_id"] == str(refs["priya"].id)
    assert assignment["match_score"] == recommendations[0]["match_score"]
    assert assignment["method"] == "ai_recommended"

    workload_response = client.get(
        f"/api/representatives/{refs['priya'].id}/workload"
    )
    assert workload_response.status_code == 200
    assert workload_response.json()["active_leads"] == 2
    assert workload_response.json()["remaining_capacity"] == 8
    assert db_session.query(Assignment).filter_by(lead_id=lead_id, is_active=True).count() == 1
    assert db_session.query(AuditLog).filter_by(action="assignment.created").count() == 1

    reassignment_response = client.post(
        f"/api/leads/{lead_id}/assign",
        json={"representative_id": str(refs["other"].id)},
    )
    assert reassignment_response.status_code == 200
    history = db_session.query(Assignment).filter_by(lead_id=lead_id).all()
    assert len(history) == 2
    assert sum(item.is_active for item in history) == 1
    assert refs["priya"].current_active_leads == 1
    assert refs["other"].current_active_leads == 8


def test_unavailable_assignment_requires_manager_token(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    refs = _seed_assignment_data(db_session)
    secret = "assignment-test-secret"
    monkeypatch.setattr(settings, "SECRET_KEY", secret)
    endpoint = f"/api/leads/{refs['lead'].id}/assign"
    payload = {
        "representative_id": str(refs["unavailable_rep"].id),
        "override_unavailable": True,
    }

    without_override = client.post(
        endpoint,
        json={"representative_id": str(refs["unavailable_rep"].id)},
    )
    assert without_override.status_code == 409

    no_token = client.post(endpoint, json=payload)
    assert no_token.status_code == 401

    representative_token = _encode_jwt(
        {
            "sub": str(refs["priya_user"].id),
            "role": "manager",
            "exp": time.time() + 300,
        },
        secret,
    )
    non_manager = client.post(
        endpoint,
        json=payload,
        headers={"Authorization": f"Bearer {representative_token}"},
    )
    assert non_manager.status_code == 403

    manager_token = _encode_jwt(
        {"sub": str(refs["manager"].id), "exp": time.time() + 300},
        secret,
    )
    allowed = client.post(
        endpoint,
        json=payload,
        headers={"Authorization": f"Bearer {manager_token}"},
    )
    assert allowed.status_code == 200
    assert allowed.json()["overrode_unavailability"] is True
    assert allowed.json()["representative_id"] == str(refs["unavailable_rep"].id)


def test_leave_status_and_dates_are_excluded_from_recommendations(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_assignment_data(db_session)
    leave_user = User(
        email="leave-dates@pharmalead.example",
        hashed_password="test-hash",
        full_name="Leave Dates Rep",
        role=UserRole.REPRESENTATIVE,
    )
    db_session.add(leave_user)
    db_session.flush()
    leave_rep = Representative(
        user=leave_user,
        max_active_leads=10,
        availability_status=RepresentativeAvailabilityStatus.AVAILABLE,
        is_available=True,
        leave_start_date=date.today() - timedelta(days=1),
        leave_end_date=date.today() + timedelta(days=1),
    )
    db_session.add(leave_rep)
    db_session.commit()

    response = client.get(
        f"/api/leads/{refs['lead'].id}/assignment-recommendation"
    )
    assert response.status_code == 200
    excluded = response.json()["excluded_representatives"]
    assert any(
        item["representative_id"] == str(leave_rep.id)
        and item["reason"] == "ON_LEAVE"
        for item in excluded
    )
    assert all(item["representative_id"] != str(leave_rep.id) for item in response.json()["recommendations"])


def test_no_available_representative_returns_unassigned_result(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_assignment_data(db_session)
    db_session.query(Representative).update({"is_available": False})
    db_session.commit()

    response = client.post(f"/api/leads/{refs['lead'].id}/assign", json={})
    assert response.status_code == 200
    assert response.json()["status"] == "UNASSIGNED"
    assert db_session.query(Assignment).filter_by(lead_id=refs["lead"].id).count() == 0


def test_stale_full_capacity_counter_does_not_block_assignment(
    client: TestClient, db_session: Session
) -> None:
    refs = _seed_assignment_data(db_session)
    refs["priya"].max_active_leads = 1
    refs["priya"].current_active_leads = 1
    refs["other"].is_available = False
    db_session.commit()

    response = client.post(
        f"/api/leads/{refs['lead'].id}/assign",
        json={"representative_id": str(refs["priya"].id)},
    )

    assert response.status_code == 200
    assert response.json()["representative_id"] == str(refs["priya"].id)
    db_session.refresh(refs["priya"])
    assert refs["priya"].current_active_leads == 1
