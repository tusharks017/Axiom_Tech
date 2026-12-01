"""End-to-end Lead Intelligence Pipeline orchestrator.

Integrates existing enrichment, duplicate detection, XGBoost/SHAP scoring,
conversion prediction, representative recommendation, and consent-aware
GenAI Next Best Action without replacing any underlying service.
"""

from __future__ import annotations

import uuid

from sqlalchemy.orm import Session

from app.models.enums import LeadStatus
from app.models.lead import Lead
from app.models.user import User
from app.schemas.lead_intelligence import LeadPipelineResponse
from app.services import (
    assignment as assignment_service,
    genai_service,
    lead_conversion_service,
    lead_intelligence_service,
    lead_scoring_service,
    lead_service,
)
from app.services.common import get_or_404, record_audit_log


def run_lead_pipeline(
    db: Session,
    lead_id: uuid.UUID,
    *,
    current_user: User | None = None,
) -> LeadPipelineResponse:
    """Execute the full AI & compliance pipeline for a lead and persist results."""
    lead = get_or_404(db, Lead, lead_id, "Lead")

    enrichment = lead_intelligence_service.enrich_lead(db, lead_id)
    duplicate_check = lead_intelligence_service.check_duplicate(db, lead_id)
    score = lead_scoring_service.score_lead(db, lead_id)
    conversion = lead_conversion_service.predict_lead_conversion(db, lead_id)
    recommendations = assignment_service.recommend_representatives(db, lead_id, top_n=5)

    # Scoring is the terminal stage of the automated qualification pipeline.
    # Do not overwrite later lifecycle states when the pipeline is re-run.
    db.refresh(lead)
    if lead.status in {LeadStatus.NEW, LeadStatus.ENRICHED, LeadStatus.QUALIFIED}:
        lead.status = LeadStatus.SCORED
        db.commit()

    next_action = None
    try:
        next_action = genai_service.recommend_next_action(db, lead_id)
        db.refresh(lead)
        lead.ai_recommended_actions = [next_action.model_dump(mode="json")]
        db.commit()
    except Exception:  # noqa: BLE001
        # Keep pipeline resilient if external LLM key is unset or consent blocks outreach.
        db.rollback()

    record_audit_log(
        db,
        action="lead.pipeline_executed",
        entity_type="lead",
        entity_id=lead_id,
        user_id=current_user.id if current_user else None,
        new_values={
            "score": score.score,
            "qualification": score.qualification.value,
            "conversion_probability": conversion.conversion_probability,
            "risk_level": conversion.risk_level.value,
            "duplicate_detected": duplicate_check.duplicate_detected,
            "next_action": next_action.action if next_action else None,
        },
    )
    db.commit()

    updated_lead = lead_service.get_lead(db, lead_id)
    return LeadPipelineResponse(
        lead=updated_lead,
        enrichment=enrichment,
        duplicate_check=duplicate_check,
        score=score,
        conversion=conversion,
        recommendations=recommendations,
        next_action=next_action,
    )
