"""Business logic for LeadInteraction logging and history."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy.orm import Session

from app.core.exceptions import BadRequestError
from app.models.enums import InteractionDirection, InteractionType
from app.models.lead import Lead
from app.models.lead_interaction import LeadInteraction
from app.models.representative import Representative
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.lead_interaction import (
    InteractionSortBy,
    LeadInteractionCreate,
    LeadInteractionRead,
)
from app.services.common import get_or_404, paginate_and_sort, record_audit_log

_INTERACTION_SORT_COLUMNS = {
    InteractionSortBy.OCCURRED_AT: LeadInteraction.occurred_at,
    InteractionSortBy.CREATED_AT: LeadInteraction.created_at,
    InteractionSortBy.INTERACTION_TYPE: LeadInteraction.interaction_type,
}


def create_interaction(
    db: Session,
    lead_id: uuid.UUID,
    payload: LeadInteractionCreate,
) -> LeadInteractionRead:
    """Record a new interaction against an existing lead."""
    lead = get_or_404(db, Lead, lead_id, "Lead")

    if payload.lead_id is not None and payload.lead_id != lead_id:
        raise BadRequestError(
            "Body lead_id does not match URL path lead_id.",
            details={"path_lead_id": str(lead_id), "body_lead_id": str(payload.lead_id)},
        )

    if payload.representative_id is not None:
        get_or_404(db, Representative, payload.representative_id, "Representative")

    data = payload.model_dump(exclude={"lead_id"})
    if data.get("occurred_at") is None:
        data["occurred_at"] = datetime.now(timezone.utc)

    interaction = LeadInteraction(lead_id=lead_id, **data)
    db.add(interaction)
    db.flush()

    occurred_at = interaction.occurred_at
    if occurred_at.tzinfo is None:
        occurred_at = occurred_at.replace(tzinfo=timezone.utc)
    last_eng = lead.last_engagement_at
    if last_eng is not None and last_eng.tzinfo is None:
        last_eng = last_eng.replace(tzinfo=timezone.utc)

    if last_eng is None or occurred_at > last_eng:
        lead.last_engagement_at = occurred_at

    record_audit_log(
        db,
        action="lead_interaction.created",
        entity_type="lead_interaction",
        entity_id=interaction.id,
        new_values={
            "lead_id": str(lead_id),
            "interaction_type": interaction.interaction_type.value,
            "direction": interaction.direction.value,
        },
    )

    db.commit()
    db.refresh(interaction)
    return LeadInteractionRead.model_validate(interaction)


def list_interactions(
    db: Session,
    lead_id: uuid.UUID,
    *,
    page: int = 1,
    page_size: int = 25,
    interaction_type: InteractionType | None = None,
    direction: InteractionDirection | None = None,
    sort_by: InteractionSortBy = InteractionSortBy.OCCURRED_AT,
    sort_order: SortOrder = SortOrder.DESC,
) -> PaginatedResponse[LeadInteractionRead]:
    """List interactions for a specific lead with filtering, sorting, and pagination."""
    get_or_404(db, Lead, lead_id, "Lead")

    query = db.query(LeadInteraction).filter(LeadInteraction.lead_id == lead_id)

    if interaction_type is not None:
        query = query.filter(LeadInteraction.interaction_type == interaction_type)
    if direction is not None:
        query = query.filter(LeadInteraction.direction == direction)

    sort_col = _INTERACTION_SORT_COLUMNS[sort_by]
    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=sort_col,
        sort_order=sort_order,
    )

    return PaginatedResponse[LeadInteractionRead](
        items=[LeadInteractionRead.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
