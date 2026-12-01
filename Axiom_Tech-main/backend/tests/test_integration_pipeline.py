"""End-to-end integration tests for the PharmaLead AI pipeline, RBAC, consent, and audit logging."""

from __future__ import annotations

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.security import create_access_token, hash_password
from app.models.audit_log import AuditLog
from app.models.enums import OrganizationType, UserRole
from app.models.organization import Organization
from app.models.representative import Representative
from app.models.territory import Territory
from app.models.user import User


def _seed_actors(db: Session) -> dict[str, object]:
    manager = User(
        email="manager.e2e@pharmalead.ai",
        hashed_password=hash_password("Manager@1234"),
        full_name="Morgan Manager",
        role=UserRole.MANAGER,
        is_active=True,
    )
    rep_user_a = User(
        email="rep.a@pharmalead.ai",
        hashed_password=hash_password("Rep@12345"),
        full_name="Alice Rep",
        role=UserRole.REPRESENTATIVE,
        is_active=True,
    )
    rep_user_b = User(
        email="rep.b@pharmalead.ai",
        hashed_password=hash_password("Rep@12345"),
        full_name="Bob Rep",
        role=UserRole.REPRESENTATIVE,
        is_active=True,
    )
    db.add_all([manager, rep_user_a, rep_user_b])
    db.flush()

    territory = Territory(
        name="North America East",
        region="North America",
        countries=["United States", "Canada"],
        is_active=True,
    )
    org = Organization(
        name="Apex Oncology Therapeutics",
        type=OrganizationType.BIOTECH,
        headquarters_country="United States",
        industry_segment="Oncology",
    )
    db.add_all([territory, org])
    db.flush()

    rep_a = Representative(
        user_id=rep_user_a.id,
        territory_id=territory.id,
        therapeutic_areas=["Oncology", "Immunology"],
        customer_segments=["biotech"],
        max_active_leads=25,
        is_available=True,
    )
    rep_b = Representative(
        user_id=rep_user_b.id,
        territory_id=territory.id,
        therapeutic_areas=["Cardiology"],
        customer_segments=["hospital"],
        max_active_leads=25,
        is_available=True,
    )
    db.add_all([rep_a, rep_b])
    db.commit()

    return {
        "manager": manager,
        "rep_user_a": rep_user_a,
        "rep_user_b": rep_user_b,
        "rep_a": rep_a,
        "rep_b": rep_b,
        "org": org,
    }


def test_end_to_end_lead_pipeline_rbac_consent_and_audit(
    client: TestClient,
    db_session: Session,
) -> None:
    actors = _seed_actors(db_session)
    manager: User = actors["manager"]  # type: ignore[assignment]
    rep_user_a: User = actors["rep_user_a"]  # type: ignore[assignment]
    rep_user_b: User = actors["rep_user_b"]  # type: ignore[assignment]
    rep_a: Representative = actors["rep_a"]  # type: ignore[assignment]
    org: Organization = actors["org"]  # type: ignore[assignment]

    # 1. Login + failed login audit events
    bad_login = client.post(
        "/api/auth/login",
        json={"email": manager.email, "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    good_login = client.post(
        "/api/auth/login",
        json={"email": manager.email, "password": "Manager@1234"},
    )
    assert good_login.status_code == 200
    mgr_headers = {"Authorization": f"Bearer {good_login.json()['access_token']}"}
    rep_a_headers = {"Authorization": f"Bearer {create_access_token(rep_user_a.id)}"}
    rep_b_headers = {"Authorization": f"Bearer {create_access_token(rep_user_b.id)}"}

    # 2. Lead creation with automatic full pipeline execution
    create_res = client.post(
        "/api/leads?run_pipeline=true",
        headers=mgr_headers,
        json={
            "first_name": "Elena",
            "last_name": "Rostova",
            "email": "elena.rostova@apexoncology.com",
            "job_title": "VP Clinical Operations",
            "organization_id": str(org.id),
            "country": "United States",
            "therapeutic_area": "Oncology",
            "source": "conference",
            "priority": "high",
            "estimated_value": 250000,
            "consent_data_processing": True,
            "consent_marketing": False,
        },
    )
    assert create_res.status_code == 201
    lead = create_res.json()
    lead_id = lead["id"]
    assert lead["ai_qualification_score"] is not None
    assert lead["ai_conversion_probability"] is not None
    assert lead["status"] == "scored"

    # 3. Explicit pipeline endpoint returns all stages
    pipe_res = client.post(f"/api/leads/{lead_id}/pipeline", headers=mgr_headers)
    assert pipe_res.status_code == 200
    pipe_data = pipe_res.json()
    assert pipe_data["score"]["score"] >= 0
    assert 0.0 <= pipe_data["conversion"]["conversion_probability"] <= 1.0
    assert len(pipe_data["recommendations"]["recommendations"]) >= 1

    # 4. Compliance: promotional follow-up blocked without marketing consent
    blocked_followup = client.post(
        f"/api/ai/leads/{lead_id}/follow-up",
        headers=mgr_headers,
        json={"context": "Phase III trial"},
    )
    assert blocked_followup.status_code == 409

    # 5. Manager assigns lead to Representative A
    assign_res = client.post(
        f"/api/leads/{lead_id}/assign",
        headers=mgr_headers,
        json={"representative_id": str(rep_a.id)},
    )
    assert assign_res.status_code == 200
    assert assign_res.json()["representative_id"] == str(rep_a.id)

    # 6. RBAC: Rep A can read assigned lead; Rep B gets 403; Rep A gets 403 on analytics & audit logs
    assert client.get(f"/api/leads/{lead_id}", headers=rep_a_headers).status_code == 200
    assert client.get(f"/api/leads/{lead_id}", headers=rep_b_headers).status_code == 403
    assert client.delete(f"/api/leads/{lead_id}", headers=rep_a_headers).status_code == 403
    assert client.get("/api/analytics/overview", headers=rep_a_headers).status_code == 403
    assert client.get("/api/audit-logs", headers=rep_a_headers).status_code == 403

    # 7. Manager can read analytics & audit logs
    analytics_res = client.get("/api/analytics/overview", headers=mgr_headers)
    assert analytics_res.status_code == 200
    assert analytics_res.json()["total_leads"] >= 1

    audit_res = client.get("/api/audit-logs", headers=mgr_headers)
    assert audit_res.status_code == 200
    actions = {item["action"] for item in audit_res.json()["items"]}
    assert "auth.login_failed" in actions
    assert "auth.login_success" in actions
    assert "lead.created" in actions
    assert "lead.pipeline_executed" in actions

    # Confirm DB audit rows directly
    assert db_session.query(AuditLog).count() >= 4
