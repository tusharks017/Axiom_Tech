"""Authentication endpoint and security helper tests."""

from __future__ import annotations

import uuid

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models.representative import Representative


def test_register_login_and_me_flow(client: TestClient, db_session: Session) -> None:
    privileged_register = client.post(
        "/api/auth/register",
        json={
            "email": "new.admin@pharmalead.ai",
            "full_name": "Unapproved Admin",
            "password": "StrongPassword!123",
            "role": "admin",
        },
    )
    assert privileged_register.status_code == 403

    register_resp = client.post(
        "/api/auth/register",
        json={
            "email": "Alex.Rep@pharmalead.ai",
            "full_name": "Alex Rivera",
            "password": "StrongPassword!123",
        },
    )
    assert register_resp.status_code == 201
    reg_body = register_resp.json()
    assert reg_body["token_type"] == "bearer"
    assert reg_body["user"]["email"] == "alex.rep@pharmalead.ai"
    assert reg_body["user"]["role"] == "representative"

    # Duplicate email returns 409 Conflict
    dup_resp = client.post(
        "/api/auth/register",
        json={
            "email": "alex.rep@pharmalead.ai",
            "full_name": "Alex Duplicate",
            "password": "StrongPassword!123",
        },
    )
    assert dup_resp.status_code == 409
    assert dup_resp.json()["error"]["code"] == "CONFLICT"

    # Bad password returns 401
    bad_login = client.post(
        "/api/auth/login",
        json={"email": "alex.rep@pharmalead.ai", "password": "wrong-password"},
    )
    assert bad_login.status_code == 401

    # Valid login returns JWT usable on /api/auth/me
    login_resp = client.post(
        "/api/auth/login",
        json={"email": "alex.rep@pharmalead.ai", "password": "StrongPassword!123"},
    )
    assert login_resp.status_code == 200
    token = login_resp.json()["access_token"]

    me_unauth = client.get("/api/auth/me")
    assert me_unauth.status_code == 401

    me_resp = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert me_resp.status_code == 200
    assert me_resp.json()["email"] == "alex.rep@pharmalead.ai"

    registered_rep = (
        db_session.query(Representative)
        .filter(Representative.user_id == uuid.UUID(reg_body["user"]["id"]))
        .one()
    )
    assert registered_rep.current_active_leads == 0

    create_lead = client.post(
        "/api/leads",
        headers={"Authorization": f"Bearer {token}"},
        json={
            "first_name": "Created",
            "last_name": "ByRep",
            "email": "created.by.rep@pharmalead.ai",
            "source": "website",
        },
    )
    assert create_lead.status_code == 201
    assert create_lead.json()["assigned_representative_id"] == str(registered_rep.id)

    visible_leads = client.get(
        "/api/leads",
        headers={"Authorization": f"Bearer {token}"},
    )
    assert visible_leads.status_code == 200
    assert visible_leads.json()["total"] == 1
