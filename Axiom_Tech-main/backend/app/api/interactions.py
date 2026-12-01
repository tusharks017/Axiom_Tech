"""REST API routes for Lead Interactions."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.enums import InteractionDirection, InteractionType
from app.schemas.common import ErrorResponse, PaginatedResponse, SortOrder
from app.schemas.lead_interaction import (
    InteractionSortBy,
    LeadInteractionCreate,
    LeadInteractionRead,
)
from app.services import interaction_service

router = APIRouter(prefix="/leads/{lead_id}/interactions", tags=["interactions"])


@router.post(
    "",
    response_model=LeadInteractionRead,
    status_code=status.HTTP_201_CREATED,
    responses={
        400: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
        422: {"model": ErrorResponse},
    },
    summary="Log a new interaction for a lead",
)
def create_lead_interaction(
    lead_id: uuid.UUID,
    payload: LeadInteractionCreate,
    db: Session = Depends(get_db),
) -> LeadInteractionRead:
    return interaction_service.create_interaction(db, lead_id, payload)


@router.get(
    "",
    response_model=PaginatedResponse[LeadInteractionRead],
    responses={404: {"model": ErrorResponse}},
    summary="List interactions for a lead",
)
def list_lead_interactions(
    lead_id: uuid.UUID,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    interaction_type: InteractionType | None = Query(default=None),
    direction: InteractionDirection | None = Query(default=None),
    sort_by: InteractionSortBy = Query(default=InteractionSortBy.OCCURRED_AT),
    sort_order: SortOrder = Query(default=SortOrder.DESC),
    db: Session = Depends(get_db),
) -> PaginatedResponse[LeadInteractionRead]:
    return interaction_service.list_interactions(
        db,
        lead_id,
        page=page,
        page_size=page_size,
        interaction_type=interaction_type,
        direction=direction,
        sort_by=sort_by,
        sort_order=sort_order,
    )
