"""Focused tests for copilot consent, rule selection, and scoped data tools."""

from __future__ import annotations

import pytest

from app.models import Lead, Organization, Product, Representative, User
from app.models.enums import (
    LeadPriority,
    LeadStatus,
    OrganizationType,
    UserRole,
)
from genai.tools import choose_next_action, get_lead_context


def test_next_action_obeys_consent_closed_status_and_ml_values() -> None:
    without_consent = choose_next_action(
        {
            "marketing_consent": False,
            "lead_status": "qualified",
            "assigned_representative": "Alex Rep",
            "previous_interactions": [],
            "lead_score": 99,
            "conversion_probability": 0.99,
            "days_since_last_engagement": 0,
        }
    )
    assert without_consent["action"] == "WAIT"
    assert without_consent["channel"] == "internal"

    closed = choose_next_action(
        {
            "marketing_consent": True,
            "lead_status": "converted",
            "assigned_representative": "Alex Rep",
            "previous_interactions": [],
            "lead_score": 99,
            "conversion_probability": 0.99,
            "days_since_last_engagement": 0,
        }
    )
    assert closed["action"] == "WAIT"

    high_score = choose_next_action(
        {
            "marketing_consent": True,
            "lead_status": "qualified",
            "assigned_representative": "Alex Rep",
            "previous_interactions": [],
            "lead_score": 80,
            "conversion_probability": 0.2,
            "days_since_last_engagement": 0,
        }
    )
    assert high_score["action"] == "CALL"
    assert high_score["channel"] == "phone"


def test_context_requires_processing_consent_and_excludes_sensitive_text(
    db_session,
) -> None:
    organization = Organization(
        name="Northstar Bio",
        type=OrganizationType.BIOTECH,
        headquarters_country="US",
    )
    user = User(
        email="rep@pharmalead.example",
        hashed_password="not-a-real-password-hash",
        full_name="Alex Rep",
        role=UserRole.REPRESENTATIVE,
    )
    product = Product(name="Research Platform", therapeutic_area="oncology")
    db_session.add_all([organization, user, product])
    db_session.flush()
    representative = Representative(user_id=user.id)
    db_session.add(representative)
    db_session.flush()
    lead = Lead(
        first_name="Sam",
        last_name="Customer",
        email="sam.customer@example.com",
        organization_id=organization.id,
        assigned_representative_id=representative.id,
        therapeutic_area="oncology",
        consent_data_processing=False,
        consent_marketing=True,
        status=LeadStatus.QUALIFIED,
        priority=LeadPriority.HIGH,
    )
    lead.products = [product]
    db_session.add(lead)
    db_session.commit()

    from app.core.exceptions import ConflictError

    with pytest.raises(ConflictError):
        get_lead_context(db_session, lead.id)

    lead.consent_data_processing = True
    db_session.commit()
    context = get_lead_context(db_session, lead.id)
    assert context["organization"] == "Northstar Bio"
    assert context["product_interest"] == ["Research Platform"]
    assert "contact_first_name" not in context
    assert "email" not in context
