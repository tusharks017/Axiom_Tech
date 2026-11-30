"""REST API routes for Territories."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.territory import Territory
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.territory import TerritoryCreate, TerritoryRead
from app.services.common import paginate_and_sort

router = APIRouter(prefix="/territories", tags=["territories"])


@router.get(
    "",
    response_model=PaginatedResponse[TerritoryRead],
    summary="List sales territories",
)
def list_territories(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    is_active: bool | None = Query(default=True),
    region: str | None = Query(default=None, min_length=1, max_length=255),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    db: Session = Depends(get_db),
) -> PaginatedResponse[TerritoryRead]:
    query = db.query(Territory)
    if is_active is not None:
        query = query.filter(Territory.is_active == is_active)
    if region:
        query = query.filter(Territory.region.ilike(f"%{region.strip()}%"))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(Territory.name.ilike(term), Territory.region.ilike(term)))

    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=Territory.name,
        sort_order=SortOrder.ASC,
    )
    return PaginatedResponse[TerritoryRead](
        items=[TerritoryRead.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=TerritoryRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new sales territory",
)
def create_territory(
    payload: TerritoryCreate,
    db: Session = Depends(get_db),
) -> TerritoryRead:
    territory = Territory(**payload.model_dump())
    db.add(territory)
    db.commit()
    db.refresh(territory)
    return TerritoryRead.model_validate(territory)
