"""REST API routes for Organizations."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.enums import OrganizationType
from app.schemas.common import ErrorResponse, PaginatedResponse, SortOrder
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationRead,
    OrganizationSortBy,
)
from app.services import organization_service

router = APIRouter(prefix="/organizations", tags=["organizations"])


@router.post(
    "",
    response_model=OrganizationRead,
    status_code=status.HTTP_201_CREATED,
    responses={422: {"model": ErrorResponse}},
    summary="Create a new organization",
)
def create_organization(
    payload: OrganizationCreate,
    db: Session = Depends(get_db),
) -> OrganizationRead:
    return organization_service.create_organization(db, payload)


@router.get(
    "",
    response_model=PaginatedResponse[OrganizationRead],
    summary="List organizations with pagination, filtering, and sorting",
)
def list_organizations(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    org_type: OrganizationType | None = Query(default=None, alias="type"),
    country: str | None = Query(default=None, min_length=1, max_length=100),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    sort_by: OrganizationSortBy = Query(default=OrganizationSortBy.CREATED_AT),
    sort_order: SortOrder = Query(default=SortOrder.DESC),
    db: Session = Depends(get_db),
) -> PaginatedResponse[OrganizationRead]:
    return organization_service.list_organizations(
        db,
        page=page,
        page_size=page_size,
        org_type=org_type,
        country=country,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/{organization_id}",
    response_model=OrganizationRead,
    responses={404: {"model": ErrorResponse}},
    summary="Get organization by ID",
)
def get_organization(
    organization_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> OrganizationRead:
    return organization_service.get_organization(db, organization_id)
