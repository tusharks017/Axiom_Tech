"""Authentication endpoint and security helper tests."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_register_login_and_me_flow(client: TestClient) -> None:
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
