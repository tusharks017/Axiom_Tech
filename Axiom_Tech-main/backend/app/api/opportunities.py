"""REST API routes for Opportunities."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.enums import OpportunityStage
from app.schemas.common import ErrorResponse, MessageResponse, PaginatedResponse, SortOrder
from app.schemas.opportunity import (
    OpportunityCreate,
    OpportunityDetail,
    OpportunitySortBy,
    OpportunityUpdate,
)
from app.services import opportunity_service

router = APIRouter(prefix="/opportunities", tags=["opportunities"])


@router.post(
    "",
    response_model=OpportunityDetail,
    status_code=status.HTTP_201_CREATED,
    responses={404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    summary="Create an opportunity from a lead",
)
def create_opportunity(
    payload: OpportunityCreate,
    db: Session = Depends(get_db),
) -> OpportunityDetail:
    return opportunity_service.create_opportunity(db, payload)


@router.get(
    "",
    response_model=PaginatedResponse[OpportunityDetail],
    summary="List opportunities with stage filtering, value range, stalled filter, and sorting",
)
def list_opportunities(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    stage: OpportunityStage | None = Query(default=None),
    representative_id: uuid.UUID | None = Query(default=None),
    lead_id: uuid.UUID | None = Query(default=None),
    min_value: float | None = Query(default=None, ge=0),
    max_value: float | None = Query(default=None, ge=0),
    stalled_days: int | None = Query(default=None, ge=1),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    sort_by: OpportunitySortBy = Query(default=OpportunitySortBy.CREATED_AT),
    sort_order: SortOrder = Query(default=SortOrder.DESC),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OpportunityDetail]:
    return opportunity_service.list_opportunities(
        db,
        page=page,
        page_size=page_size,
        stage=stage,
        representative_id=representative_id,
        lead_id=lead_id,
        min_value=min_value,
        max_value=max_value,
        stalled_days=stalled_days,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/{opportunity_id}",
    response_model=OpportunityDetail,
    responses={404: {"model": ErrorResponse}},
    summary="Get opportunity details by ID",
)
def get_opportunity(
    opportunity_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> OpportunityDetail:
    return opportunity_service.get_opportunity(db, opportunity_id)


@router.put(
    "/{opportunity_id}",
    response_model=OpportunityDetail,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Update opportunity stage, value, probability, or close details",
)
def update_opportunity(
    opportunity_id: uuid.UUID,
    payload: OpportunityUpdate,
    db: Session = Depends(get_db),
) -> OpportunityDetail:
    return opportunity_service.update_opportunity(db, opportunity_id, payload)


@router.patch(
    "/{opportunity_id}",
    response_model=OpportunityDetail,
    responses={404: {"model": ErrorResponse}, 422: {"model": ErrorResponse}},
    summary="Partially update an opportunity",
)
def patch_opportunity(
    opportunity_id: uuid.UUID,
    payload: OpportunityUpdate,
    db: Session = Depends(get_db),
) -> OpportunityDetail:
    return opportunity_service.update_opportunity(db, opportunity_id, payload)


@router.delete(
    "/{opportunity_id}",
    response_model=MessageResponse,
    responses={404: {"model": ErrorResponse}},
    summary="Delete an opportunity",
)
def delete_opportunity(
    opportunity_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> MessageResponse:
    res = opportunity_service.delete_opportunity(db, opportunity_id)
    return MessageResponse(message=res["message"])
