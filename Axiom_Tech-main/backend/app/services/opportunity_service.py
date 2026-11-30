"""Business logic for Opportunity queries and lifecycle management."""

from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.enums import LeadStatus, OpportunityStage
from app.models.lead import Lead
from app.models.opportunity import Opportunity
from app.models.representative import Representative
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityDetail,
    OpportunitySortBy,
    OpportunityUpdate,
)
from app.services.common import get_or_404, paginate_and_sort, record_audit_log

_OPP_SORT_COLUMNS = {
    OpportunitySortBy.CREATED_AT: Opportunity.created_at,
    OpportunitySortBy.UPDATED_AT: Opportunity.updated_at,
    OpportunitySortBy.VALUE: Opportunity.value,
    OpportunitySortBy.PROBABILITY: Opportunity.probability,
    OpportunitySortBy.EXPECTED_CLOSE_DATE: Opportunity.expected_close_date,
    OpportunitySortBy.STAGE: Opportunity.stage,
}

_CLOSED_STAGES = {OpportunityStage.CLOSED_WON, OpportunityStage.CLOSED_LOST}


def _to_opportunity_detail(opp: Opportunity) -> OpportunityDetail:
    detail = OpportunityDetail.model_validate(opp)
    if opp.lead is not None:
        detail.lead_name = f"{opp.lead.first_name} {opp.lead.last_name}".strip()
        detail.lead_email = opp.lead.email
        if opp.lead.organization is not None:
            detail.organization_name = opp.lead.organization.name
    if opp.representative is not None and opp.representative.user is not None:
        detail.representative_name = opp.representative.user.full_name
    return detail


def _load_opportunity_or_404(db: Session, opportunity_id: uuid.UUID) -> Opportunity:
    opp = (
        db.query(Opportunity)
        .options(
            joinedload(Opportunity.lead).joinedload(Lead.organization),
            joinedload(Opportunity.representative).joinedload(Representative.user),
        )
        .filter(Opportunity.id == opportunity_id)
        .first()
    )
    if opp is None:
        raise NotFoundError("Opportunity", opportunity_id)
    return opp


def create_opportunity(
    db: Session,
    payload: OpportunityCreate,
) -> OpportunityDetail:
    """Create a new opportunity from a lead and assign it to a representative."""
    lead = get_or_404(db, Lead, payload.lead_id, "Lead")
    rep = get_or_404(db, Representative, payload.representative_id, "Representative")

    if lead.duplicate_of_id is not None:
        raise ConflictError("Cannot create an opportunity from a duplicate lead.")

    now = datetime.now(timezone.utc)
    closed_at = now if payload.stage in _CLOSED_STAGES else None

    opp = Opportunity(
        lead_id=lead.id,
        representative_id=rep.id,
        title=payload.title,
        stage=payload.stage,
        value=payload.value if payload.value is not None else lead.estimated_value,
        probability=(
            payload.probability
            if payload.probability is not None
            else lead.ai_conversion_probability
        ),
        expected_close_date=payload.expected_close_date,
        closed_at=closed_at,
        notes=payload.notes,
    )
    db.add(opp)

    if lead.status not in {LeadStatus.DISQUALIFIED, LeadStatus.LOST}:
        lead.status = LeadStatus.CONVERTED
    if lead.assigned_representative_id is None:
        lead.assigned_representative_id = rep.id

    db.flush()
    record_audit_log(
        db,
        action="opportunity.created",
        entity_type="opportunity",
        entity_id=opp.id,
        new_values={
            "lead_id": str(lead.id),
            "representative_id": str(rep.id),
            "title": opp.title,
            "stage": opp.stage.value,
            "value": opp.value,
        },
    )
    db.commit()
    return _to_opportunity_detail(_load_opportunity_or_404(db, opp.id))


def update_opportunity(
    db: Session,
    opportunity_id: uuid.UUID,
    payload: OpportunityUpdate,
) -> OpportunityDetail:
    """Update opportunity stage, value, probability, dates, or notes."""
    opp = _load_opportunity_or_404(db, opportunity_id)
    old_values = {
        "stage": opp.stage.value,
        "value": opp.value,
        "probability": opp.probability,
    }

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(opp, field, value)

    if opp.stage in _CLOSED_STAGES:
        if opp.closed_at is None:
            opp.closed_at = datetime.now(timezone.utc)
        if opp.actual_close_date is None:
            opp.actual_close_date = datetime.now(timezone.utc).date()
    elif "stage" in update_data:
        opp.closed_at = None

    record_audit_log(
        db,
        action="opportunity.updated",
        entity_type="opportunity",
        entity_id=opp.id,
        old_values=old_values,
        new_values={k: (v.value if hasattr(v, "value") else v) for k, v in update_data.items()},
    )
    db.commit()
    return _to_opportunity_detail(_load_opportunity_or_404(db, opp.id))


def list_opportunities(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 25,
    stage: OpportunityStage | None = None,
    representative_id: uuid.UUID | None = None,
    lead_id: uuid.UUID | None = None,
    min_value: float | None = None,
    max_value: float | None = None,
    stalled_days: int | None = None,
    search: str | None = None,
    sort_by: OpportunitySortBy = OpportunitySortBy.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
) -> PaginatedResponse[OpportunityDetail]:
    """List opportunities with filtering, stalled-deal detection, search, and sorting."""
    query = db.query(Opportunity).options(
        joinedload(Opportunity.lead).joinedload(Lead.organization),
        joinedload(Opportunity.representative).joinedload(Representative.user),
    )

    if stage is not None:
        query = query.filter(Opportunity.stage == stage)
    if representative_id is not None:
        query = query.filter(Opportunity.representative_id == representative_id)
    if lead_id is not None:
        query = query.filter(Opportunity.lead_id == lead_id)
    if min_value is not None:
        query = query.filter(Opportunity.value >= min_value)
    if max_value is not None:
        query = query.filter(Opportunity.value <= max_value)
    if stalled_days is not None:
        cutoff = datetime.now(timezone.utc) - timedelta(days=stalled_days)
        query = query.filter(
            Opportunity.stage.notin_(list(_CLOSED_STAGES)),
            Opportunity.updated_at <= cutoff,
        )
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Opportunity.title.ilike(term),
                Opportunity.notes.ilike(term),
            )
        )

    sort_col = _OPP_SORT_COLUMNS[sort_by]
    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=sort_col,
        sort_order=sort_order,
    )

    return PaginatedResponse[OpportunityDetail](
        items=[_to_opportunity_detail(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_opportunity(db: Session, opportunity_id: uuid.UUID) -> OpportunityDetail:
    """Retrieve a single opportunity with lead and representative context."""
    return _to_opportunity_detail(_load_opportunity_or_404(db, opportunity_id))


def delete_opportunity(db: Session, opportunity_id: uuid.UUID) -> dict[str, str]:
    """Delete an opportunity and record an audit entry."""
    opp = get_or_404(db, Opportunity, opportunity_id, "Opportunity")
    title = opp.title
    db.delete(opp)
    record_audit_log(
        db,
        action="opportunity.deleted",
        entity_type="opportunity",
        entity_id=opportunity_id,
        old_values={"title": title},
    )
    db.commit()
    return {"message": f"Opportunity '{title}' deleted."}
