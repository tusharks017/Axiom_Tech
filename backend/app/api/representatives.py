"""REST API routes for Representatives."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.assignment import RepresentativeWorkload
from app.schemas.common import ErrorResponse, PaginatedResponse, SortOrder
from app.schemas.representative import (
    RepresentativeCreate,
    RepresentativeDetail,
    RepresentativeSortBy,
    RepresentativeUpdate,
)
from app.services import assignment as assignment_service
from app.services import representative_service

router = APIRouter(prefix="/representatives", tags=["representatives"])


@router.get(
    "",
    response_model=PaginatedResponse[RepresentativeDetail],
    summary="List sales representatives with expertise, availability, and sorting",
)
def list_representatives(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    territory_id: uuid.UUID | None = Query(default=None),
    is_available: bool | None = Query(default=None),
    therapeutic_area: str | None = Query(default=None, min_length=1, max_length=255),
    customer_segment: str | None = Query(default=None, min_length=1, max_length=255),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    sort_by: RepresentativeSortBy = Query(default=RepresentativeSortBy.CREATED_AT),
    sort_order: SortOrder = Query(default=SortOrder.DESC),
    db: Session = Depends(get_db),
) -> PaginatedResponse[RepresentativeDetail]:
    return representative_service.list_representatives(
        db,
        page=page,
        page_size=page_size,
        territory_id=territory_id,
        is_available=is_available,
        therapeutic_area=therapeutic_area,
        customer_segment=customer_segment,
        search=search,
        sort_by=sort_by,
        sort_order=sort_order,
    )


@router.get(
    "/available",
    response_model=list[RepresentativeDetail],
    summary="List representatives currently eligible for new assignments",
)
def list_available_representatives(
    db: Session = Depends(get_db),
) -> list[RepresentativeDetail]:
    return representative_service.list_available_representatives(db)


@router.get(
    "/{representative_id}",
    response_model=RepresentativeDetail,
    responses={404: {"model": ErrorResponse}},
    summary="Get representative details by ID",
)
def get_representative(
    representative_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> RepresentativeDetail:
    return representative_service.get_representative(db, representative_id)


@router.get(
    "/{representative_id}/workload",
    response_model=RepresentativeWorkload,
    responses={404: {"model": ErrorResponse}},
    summary="Get active lead count, capacity, and utilization for a representative",
)
def get_representative_workload(
    representative_id: uuid.UUID,
    db: Session = Depends(get_db),
) -> RepresentativeWorkload:
    return assignment_service.get_representative_workload(db, representative_id)


@router.post(
    "",
    response_model=RepresentativeDetail,
    status_code=status.HTTP_201_CREATED,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 409: {"model": ErrorResponse}},
    summary="Create a representative profile (Manager/Admin only)",
)
def create_representative(
    payload: RepresentativeCreate,
    db: Session = Depends(get_db),
    _manager: User = Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
) -> RepresentativeDetail:
    return representative_service.create_representative(db, payload)


@router.patch(
    "/{representative_id}",
    response_model=RepresentativeDetail,
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}, 404: {"model": ErrorResponse}},
    summary="Update representative availability, capacity, or territory (Manager/Admin only)",
)
def patch_representative(
    representative_id: uuid.UUID,
    payload: RepresentativeUpdate,
    db: Session = Depends(get_db),
    _manager: User = Depends(require_roles(UserRole.MANAGER, UserRole.ADMIN)),
) -> RepresentativeDetail:
    return representative_service.update_representative(db, representative_id, payload)
