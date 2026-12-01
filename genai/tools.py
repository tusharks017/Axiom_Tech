"""Narrow, read-only data tools for the sales copilot."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import LeadStatus, UserRole
from app.models.lead import Lead
from app.models.representative import Representative
from app.models.user import User
from typing import Literal, TypedDict

_CLOSED_STATUSES = {
    LeadStatus.CONVERTED,
    LeadStatus.DISQUALIFIED,
    LeadStatus.LOST,
}

class NextActionDecision(TypedDict):
    action: Literal[
        "CALL",
        "EMAIL",
        "DEMO",
        "MEETING",
        "FOLLOW_UP",
        "ESCALATE",
        "WAIT",
    ]
    channel: str
    timeline: str
    reason: str



def authorize_lead_access(db: Session, lead_id: uuid.UUID, user: User) -> Lead:
    """Allow managers/admins or the representative assigned to this lead."""
    lead = (
        db.query(Lead)
        .options(joinedload(Lead.assigned_representative))
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)
    if user.role in {UserRole.ADMIN, UserRole.MANAGER}:
        return lead
    representative = user.representative
    if representative is None or lead.assigned_representative_id != representative.id:
        from fastapi import HTTPException, status

        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You may only use the copilot for leads assigned to you.",
        )
    return lead


def get_lead_context(
    db: Session,
    lead_id: uuid.UUID,
    *,
    include_contact_first_name: bool = False,
) -> dict:
    """Return only consented, relevant CRM fields; omit contact and interaction text."""
    lead = (
        db.query(Lead)
        .options(
            joinedload(Lead.organization),
            selectinload(Lead.products),
            joinedload(Lead.assigned_representative).joinedload(Representative.user),
            selectinload(Lead.interactions),
        )
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)
    if not lead.consent_data_processing:
        raise ConflictError(
            "AI processing is unavailable without data-processing consent."
        )

    organization = lead.organization
    representative = lead.assigned_representative
    user = representative.user if representative else None
    location_parts = [
        lead.city or (organization.headquarters_city if organization else None),
        lead.state or (organization.headquarters_state if organization else None),
        lead.country or (organization.headquarters_country if organization else None),
    ]
    now = datetime.now(timezone.utc)
    interactions = sorted(
        lead.interactions,
        key=lambda interaction: interaction.occurred_at or interaction.created_at,
        reverse=True,
    )
    last_interaction = interactions[0] if interactions else None
    last_engagement = lead.last_engagement_at or (
        last_interaction.occurred_at if last_interaction else None
    )
    if last_engagement is not None and last_engagement.tzinfo is None:
        last_engagement = last_engagement.replace(tzinfo=timezone.utc)
    days_since_engagement = (
        max(0, (now - last_engagement).days) if last_engagement else None
    )

    risks: list[str] = []
    if lead.ai_qualification_score is None:
        risks.append("ML qualification score is not available.")
    if lead.ai_conversion_probability is None:
        risks.append("ML conversion probability is not available.")
    if representative is None:
        risks.append("No representative is currently assigned.")
    if days_since_engagement is None:
        risks.append("No engagement date is recorded.")
    elif days_since_engagement > 30:
        risks.append("No recorded engagement in the last 30 days.")
    if not lead.consent_marketing:
        risks.append("Marketing consent is not recorded.")
    if lead.status in _CLOSED_STATUSES:
        risks.append(f"Lead status is {lead.status.value}; outreach should stop.")
    if (
        lead.ai_conversion_probability is not None
        and lead.ai_conversion_probability < 0.2
    ):
        risks.append("ML conversion probability is low.")

    context = {
        "lead_id": str(lead.id),
        "organization": organization.name if organization else None,
        "customer_type": organization.type.value if organization else None,
        "location": ", ".join(part for part in location_parts if part) or None,
        "therapeutic_area": lead.therapeutic_area,
        "product_interest": [product.name for product in lead.products],
        "engagement_score": lead.engagement_score,
        "days_since_last_engagement": days_since_engagement,
        "interaction_count": len(interactions),
        "previous_interactions": [
            {
                "type": interaction.interaction_type.value,
                "direction": interaction.direction.value,
                "date": interaction.occurred_at.isoformat(),
            }
            for interaction in interactions[:10]
        ],
        "lead_status": lead.status.value,
        "priority": lead.priority.value,
        "purchase_intent": lead.purchase_intent.value if lead.purchase_intent else None,
        "purchase_timeline": (
            lead.purchase_timeline.value if lead.purchase_timeline else None
        ),
        "lead_score": lead.ai_qualification_score,
        "conversion_probability": lead.ai_conversion_probability,
        "assigned_representative": user.full_name if user else None,
        "marketing_consent": lead.consent_marketing,
        "data_processing_consent": lead.consent_data_processing,
        "risks": risks,
    }
    if include_contact_first_name:
        context["contact_first_name"] = lead.first_name
    return context


def choose_next_action(context: dict) -> dict[str, str]:
    """Apply deterministic business and consent rules before asking for rationale."""
    if not context["marketing_consent"]:
        return {
            "action": "WAIT",
            "channel": "internal",
            "timeline": "Until marketing consent is recorded",
            "reason": "Outbound contact is not permitted without marketing consent.",
        }
    if context["lead_status"] in {status.value for status in _CLOSED_STATUSES}:
        return {
            "action": "WAIT",
            "channel": "none",
            "timeline": "No outreach",
            "reason": "The lead is in a closed status; do not initiate further outreach.",
        }
    if context["assigned_representative"] is None:
        return {
            "action": "ESCALATE",
            "channel": "internal",
            "timeline": "Before any customer outreach",
            "reason": "A representative must be assigned before customer contact.",
        }

    latest_type = (
        context["previous_interactions"][0]["type"]
        if context["previous_interactions"]
        else None
    )
    if latest_type == "demo":
        action, channel, timeline = "FOLLOW_UP", "email", "Within 2 business days"
    elif context["lead_status"] in {"engaged", "negotiation"}:
        action, channel, timeline = "MEETING", "email", "Within 2 business days"
    elif (
        (context["lead_score"] is not None and context["lead_score"] >= 75)
        or (
            context["conversion_probability"] is not None
            and context["conversion_probability"] >= 0.6
        )
    ):
        action, channel, timeline = "CALL", "phone", "Within 1 business day"
    elif (
        context["days_since_last_engagement"] is not None
        and context["days_since_last_engagement"] > 30
    ):
        action, channel, timeline = "FOLLOW_UP", "email", "Within 2 business days"
    else:
        action, channel, timeline = "EMAIL", "email", "Within 2 business days"

    return {
        "action": action,
        "channel": channel,
        "timeline": timeline,
        "reason": (
            "Selected from recorded lead status, consent, engagement, assignment, "
            "and existing ML predictions."
        ),
    }
