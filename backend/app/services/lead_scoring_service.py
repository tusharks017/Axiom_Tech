"""Lead qualification and 0-100 scoring service backed by Joblib ML + SHAP."""

from __future__ import annotations

import sys
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.exceptions import NotFoundError
from app.models.enums import InteractionType
from app.models.lead import Lead
from app.schemas.lead_intelligence import LeadScoreResponse, QualificationTier, ScoreFactor

_REPO_ROOT = Path(__file__).resolve().parents[3]
if str(_REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(_REPO_ROOT))

from ml.explain import explain_lead_score  # noqa: E402


def _infer_organization_size(employee_count_range: str | None) -> str | None:
    if not employee_count_range:
        return None
    text = employee_count_range.strip().lower()
    if any(token in text for token in ("1-50", "51-200", "1-10", "11-50", "small")):
        return "small"
    if any(token in text for token in ("201-500", "501-1000", "medium")):
        return "medium"
    if any(token in text for token in ("1001-5000", "large")):
        return "large"
    if any(token in text for token in ("5001", "10000", "enterprise", "10001+")):
        return "enterprise"
    return None


def _build_lead_feature_dict(lead: Lead) -> dict[str, Any]:
    """Map ORM Lead + Organization + Products + Interactions to ML feature schema."""
    org = lead.organization
    interactions = lead.interactions or []

    combined_text = " ".join(
        part
        for part in [
            lead.notes or "",
            *(i.subject or "" for i in interactions),
            *(i.content or "" for i in interactions),
            *(i.outcome or "" for i in interactions),
        ]
        if part
    ).casefold()

    webinar_count = sum(
        1 for i in interactions if i.interaction_type == InteractionType.WEBINAR
    )
    has_demo_interaction = any(
        i.interaction_type == InteractionType.DEMO for i in interactions
    )
    demo_request = int(
        has_demo_interaction
        or any(phrase in combined_text for phrase in ("demo", "product demonstration"))
    )
    quotation_request = int(
        any(
            phrase in combined_text
            for phrase in ("quote", "quotation", "pricing", "rfp", "proposal")
        )
    )

    now = datetime.now(timezone.utc)
    reference_dt = lead.last_engagement_at
    if reference_dt is None and interactions:
        reference_dt = max(i.occurred_at for i in interactions)
    if reference_dt is None:
        reference_dt = lead.created_at

    if reference_dt is not None:
        if reference_dt.tzinfo is None:
            reference_dt = reference_dt.replace(tzinfo=timezone.utc)
        days_since_last_contact = max(0, (now - reference_dt).days)
    else:
        days_since_last_contact = 30

    if lead.consent_marketing and lead.consent_data_processing:
        consent_status = "full_consent"
    elif lead.consent_data_processing:
        consent_status = "data_only"
    else:
        consent_status = "no_consent"

    primary_product = lead.products[0] if lead.products else None

    return {
        "organization_type": org.type.value if org else "other",
        "organization_size": _infer_organization_size(
            org.employee_count_range if org else None
        ),
        "geography": lead.country or (org.headquarters_country if org else None),
        "therapeutic_area": lead.therapeutic_area,
        "product_interest": primary_product.name if primary_product else None,
        "product_category": primary_product.category if primary_product else None,
        "purchase_intent": lead.purchase_intent.value if lead.purchase_intent else None,
        "purchase_timeline": (
            lead.purchase_timeline.value if lead.purchase_timeline else None
        ),
        "engagement_score": lead.engagement_score,
        "website_visits": 0,
        "webinar_attendance": webinar_count,
        "demo_request": demo_request,
        "quotation_request": quotation_request,
        "previous_interactions": len(interactions),
        "days_since_last_contact": days_since_last_contact,
        "estimated_opportunity_value": lead.estimated_value,
        "lead_source": lead.source.value if lead.source else "other",
        "consent_status": consent_status,
    }


def score_lead(db: Session, lead_id: uuid.UUID) -> LeadScoreResponse:
    """Compute and persist ML qualification score and SHAP explanation for a lead."""
    lead = (
        db.query(Lead)
        .options(
            joinedload(Lead.organization),
            selectinload(Lead.products),
            selectinload(Lead.interactions),
        )
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)

    feature_dict = _build_lead_feature_dict(lead)
    explanation = explain_lead_score(feature_dict)

    lead.ai_qualification_score = explanation["score"]
    lead.ai_score_explanation = explanation
    db.commit()
    db.refresh(lead)

    return LeadScoreResponse(
        lead_id=lead.id,
        score=explanation["score"],
        qualification=QualificationTier(explanation["qualification"]),
        model_confidence=explanation["model_confidence"],
        class_probabilities=explanation["class_probabilities"],
        top_positive_factors=[
            ScoreFactor(**item) for item in explanation["top_positive_factors"]
        ],
        top_negative_factors=[
            ScoreFactor(**item) for item in explanation["top_negative_factors"]
        ],
        summary=explanation["summary"],
        model_name=explanation["model_name"],
    )
