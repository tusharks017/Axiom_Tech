"""Analytics aggregation service backed directly by PostgreSQL."""

from __future__ import annotations

from sqlalchemy import func
from sqlalchemy.orm import Session

from app.models.enums import LeadStatus, OpportunityStage
from app.models.lead import Lead
from app.models.lead_interaction import LeadInteraction
from app.models.opportunity import Opportunity
from app.models.organization import Organization
from app.models.representative import Representative
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    CountByKey,
    StageMetrics,
)


def _group_enum_counts(db: Session, column) -> list[CountByKey]:
    rows = db.query(column, func.count(Lead.id)).group_by(column).all()
    return [
        CountByKey(
            key=key.value if hasattr(key, "value") else (str(key) if key else "unspecified"),
            count=int(count),
        )
        for key, count in rows
    ]


def get_overview(db: Session) -> AnalyticsOverviewResponse:
    """Compute real-time pipeline and lead analytics from PostgreSQL."""
    total_leads = int(db.query(func.count(Lead.id)).scalar() or 0)
    total_organizations = int(db.query(func.count(Organization.id)).scalar() or 0)
    total_representatives = int(db.query(func.count(Representative.id)).scalar() or 0)
    available_representatives = int(
        db.query(func.count(Representative.id))
        .filter(Representative.is_available.is_(True))
        .scalar()
        or 0
    )
    total_opportunities = int(db.query(func.count(Opportunity.id)).scalar() or 0)
    total_interactions = int(db.query(func.count(LeadInteraction.id)).scalar() or 0)

    total_estimated_lead_value = float(
        db.query(func.coalesce(func.sum(Lead.estimated_value), 0.0)).scalar() or 0.0
    )
    total_pipeline_value = float(
        db.query(func.coalesce(func.sum(Opportunity.value), 0.0))
        .filter(Opportunity.stage != OpportunityStage.CLOSED_LOST)
        .scalar()
        or 0.0
    )
    won_pipeline_value = float(
        db.query(func.coalesce(func.sum(Opportunity.value), 0.0))
        .filter(Opportunity.stage == OpportunityStage.CLOSED_WON)
        .scalar()
        or 0.0
    )

    non_duplicate_leads = int(
        db.query(func.count(Lead.id))
        .filter(Lead.duplicate_of_id.is_(None))
        .scalar()
        or 0
    )
    converted_leads = int(
        db.query(func.count(Lead.id))
        .filter(
            Lead.duplicate_of_id.is_(None),
            Lead.status == LeadStatus.CONVERTED,
        )
        .scalar()
        or 0
    )
    lead_conversion_rate = (
        round(converted_leads / non_duplicate_leads, 4)
        if non_duplicate_leads > 0
        else 0.0
    )

    opp_rows = (
        db.query(
            Opportunity.stage,
            func.count(Opportunity.id),
            func.coalesce(func.sum(Opportunity.value), 0.0),
        )
        .group_by(Opportunity.stage)
        .all()
    )
    opportunities_by_stage = [
        StageMetrics(
            stage=stage.value if hasattr(stage, "value") else str(stage),
            count=int(count),
            total_value=float(total_val),
        )
        for stage, count, total_val in opp_rows
    ]

    # Real averages only — remain None (null) until ML phases populate AI fields
    avg_ai_score = db.query(func.avg(Lead.ai_qualification_score)).scalar()
    avg_ai_prob = db.query(func.avg(Lead.ai_conversion_probability)).scalar()

    return AnalyticsOverviewResponse(
        total_leads=total_leads,
        total_organizations=total_organizations,
        total_representatives=total_representatives,
        available_representatives=available_representatives,
        total_opportunities=total_opportunities,
        total_interactions=total_interactions,
        total_estimated_lead_value=total_estimated_lead_value,
        total_pipeline_value=total_pipeline_value,
        won_pipeline_value=won_pipeline_value,
        lead_conversion_rate=lead_conversion_rate,
        leads_by_status=_group_enum_counts(db, Lead.status),
        leads_by_priority=_group_enum_counts(db, Lead.priority),
        leads_by_source=_group_enum_counts(db, Lead.source),
        leads_by_therapeutic_area=_group_enum_counts(db, Lead.therapeutic_area),
        opportunities_by_stage=opportunities_by_stage,
        avg_ai_qualification_score=(
            round(float(avg_ai_score), 2) if avg_ai_score is not None else None
        ),
        avg_ai_conversion_probability=(
            round(float(avg_ai_prob), 4) if avg_ai_prob is not None else None
        ),
    )
