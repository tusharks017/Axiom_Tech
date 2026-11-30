"""Analytics aggregation service backed directly by PostgreSQL."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from app.models.enums import LeadStatus, OpportunityStage
from app.models.lead import Lead
from app.models.lead_interaction import LeadInteraction
from app.models.opportunity import Opportunity
from app.models.organization import Organization
from app.models.representative import Representative
from app.schemas.analytics import (
    AnalyticsOverviewResponse,
    CountByKey,
    RepWorkloadSummary,
    StageMetrics,
    TerritoryMetrics,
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

    # Full-DB qualification & conversion probability distributions
    qual_counts = {"High (70-100)": 0, "Medium (40-69)": 0, "Low (0-39)": 0, "Unscored": 0}
    conv_counts = {"0-25%": 0, "25-50%": 0, "50-75%": 0, "75-100%": 0, "Pending": 0}
    for score, prob in db.query(Lead.ai_qualification_score, Lead.ai_conversion_probability).all():
        if score is None:
            qual_counts["Unscored"] += 1
        elif score >= 70:
            qual_counts["High (70-100)"] += 1
        elif score >= 40:
            qual_counts["Medium (40-69)"] += 1
        else:
            qual_counts["Low (0-39)"] += 1

        if prob is None:
            conv_counts["Pending"] += 1
        elif prob < 0.25:
            conv_counts["0-25%"] += 1
        elif prob < 0.5:
            conv_counts["25-50%"] += 1
        elif prob < 0.75:
            conv_counts["50-75%"] += 1
        else:
            conv_counts["75-100%"] += 1

    qualification_distribution = [
        CountByKey(key=k, count=v) for k, v in qual_counts.items() if v > 0
    ]
    conversion_probability_buckets = [
        CountByKey(key=k, count=v) for k, v in conv_counts.items()
    ]

    # Territory performance & representative workload
    reps = (
        db.query(Representative)
        .options(joinedload(Representative.user), joinedload(Representative.territory))
        .all()
    )
    territory_map: dict[str, dict] = {}
    representative_workload: list[RepWorkloadSummary] = []
    for rep in reps:
        t_name = rep.territory.name if rep.territory is not None else "Unassigned"
        if t_name not in territory_map:
            territory_map[t_name] = {"rep_count": 0, "ytd_revenue": 0.0, "deals_closed": 0}
        territory_map[t_name]["rep_count"] += 1
        territory_map[t_name]["ytd_revenue"] += float(rep.ytd_revenue or 0.0)
        territory_map[t_name]["deals_closed"] += int(rep.total_deals_closed or 0)

        max_leads = max(1, int(rep.max_active_leads or 50))
        active_leads = int(rep.current_active_leads or 0)
        representative_workload.append(
            RepWorkloadSummary(
                representative_id=str(rep.id),
                representative_name=rep.user.full_name if rep.user else "Rep",
                active_leads=active_leads,
                max_active_leads=max_leads,
                utilization_percent=round((active_leads / max_leads) * 100, 1),
            )
        )

    territory_performance = [
        TerritoryMetrics(
            territory=t_name,
            rep_count=vals["rep_count"],
            ytd_revenue=vals["ytd_revenue"],
            deals_closed=vals["deals_closed"],
        )
        for t_name, vals in territory_map.items()
    ]

    stalled_cutoff = datetime.now(timezone.utc) - timedelta(days=14)
    stalled_opportunities_count = int(
        db.query(func.count(Opportunity.id))
        .filter(
            Opportunity.stage.notin_([OpportunityStage.CLOSED_WON, OpportunityStage.CLOSED_LOST]),
            Opportunity.updated_at <= stalled_cutoff,
        )
        .scalar()
        or 0
    )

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
        qualification_distribution=qualification_distribution,
        conversion_probability_buckets=conversion_probability_buckets,
        territory_performance=territory_performance,
        representative_workload=representative_workload,
        stalled_opportunities_count=stalled_opportunities_count,
        avg_ai_qualification_score=(
            round(float(avg_ai_score), 2) if avg_ai_score is not None else None
        ),
        avg_ai_conversion_probability=(
            round(float(avg_ai_prob), 4) if avg_ai_prob is not None else None
        ),
    )
