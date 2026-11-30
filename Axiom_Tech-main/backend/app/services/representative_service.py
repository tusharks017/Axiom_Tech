"""Business logic for Representative queries."""

from __future__ import annotations

import uuid

from sqlalchemy import String, cast, or_
from sqlalchemy.orm import Session, joinedload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.representative import Representative
from app.models.territory import Territory
from app.models.user import User
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.representative import (
    RepresentativeCreate,
    RepresentativeDetail,
    RepresentativeSortBy,
    RepresentativeUpdate,
)
from app.schemas.territory import TerritoryRead
from app.services.common import get_or_404, paginate_and_sort

_REP_SORT_COLUMNS = {
    RepresentativeSortBy.CREATED_AT: Representative.created_at,
    RepresentativeSortBy.CURRENT_ACTIVE_LEADS: Representative.current_active_leads,
    RepresentativeSortBy.AVG_CONVERSION_RATE: Representative.avg_conversion_rate,
    RepresentativeSortBy.AVG_DEAL_SIZE: Representative.avg_deal_size,
    RepresentativeSortBy.TOTAL_DEALS_CLOSED: Representative.total_deals_closed,
    RepresentativeSortBy.YTD_REVENUE: Representative.ytd_revenue,
}


def _to_rep_detail(rep: Representative) -> RepresentativeDetail:
    detail = RepresentativeDetail.model_validate(rep)
    if rep.user is not None:
        detail.full_name = rep.user.full_name
        detail.email = rep.user.email
        detail.user_is_active = rep.user.is_active
    if rep.territory is not None:
        detail.territory = TerritoryRead.model_validate(rep.territory)
    return detail


def list_representatives(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 25,
    territory_id: uuid.UUID | None = None,
    is_available: bool | None = None,
    therapeutic_area: str | None = None,
    customer_segment: str | None = None,
    search: str | None = None,
    sort_by: RepresentativeSortBy = RepresentativeSortBy.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
) -> PaginatedResponse[RepresentativeDetail]:
    """List sales representatives with expertise, availability, and search filters."""
    query = (
        db.query(Representative)
        .join(Representative.user)
        .options(
            joinedload(Representative.user),
            joinedload(Representative.territory),
        )
    )

    if territory_id is not None:
        query = query.filter(Representative.territory_id == territory_id)
    if is_available is not None:
        query = query.filter(Representative.is_available == is_available)
    if therapeutic_area:
        query = query.filter(
            cast(Representative.therapeutic_areas, String).ilike(
                f'%"{therapeutic_area.strip()}"%'
            )
        )
    if customer_segment:
        query = query.filter(
            cast(Representative.customer_segments, String).ilike(
                f'%"{customer_segment.strip()}"%'
            )
        )
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                User.full_name.ilike(term),
                User.email.ilike(term),
                cast(Representative.specializations, String).ilike(term),
            )
        )

    sort_col = _REP_SORT_COLUMNS[sort_by]
    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=sort_col,
        sort_order=sort_order,
    )

    return PaginatedResponse[RepresentativeDetail](
        items=[_to_rep_detail(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_representative(
    db: Session, representative_id: uuid.UUID
) -> RepresentativeDetail:
    """Retrieve a single representative with user identity and territory."""
    rep = (
        db.query(Representative)
        .options(
            joinedload(Representative.user),
            joinedload(Representative.territory),
        )
        .filter(Representative.id == representative_id)
        .first()
    )
    if rep is None:
        raise NotFoundError("Representative", representative_id)
    return _to_rep_detail(rep)


def create_representative(
    db: Session,
    payload: RepresentativeCreate,
) -> RepresentativeDetail:
    """Create a representative profile for an existing user."""
    get_or_404(db, User, payload.user_id, "User")
    existing = (
        db.query(Representative)
        .filter(Representative.user_id == payload.user_id)
        .first()
    )
    if existing is not None:
        raise ConflictError("A representative profile already exists for this user.")
    if payload.territory_id is not None:
        get_or_404(db, Territory, payload.territory_id, "Territory")

    rep = Representative(**payload.model_dump())
    db.add(rep)
    db.commit()
    return get_representative(db, rep.id)


def update_representative(
    db: Session,
    representative_id: uuid.UUID,
    payload: RepresentativeUpdate,
) -> RepresentativeDetail:
    """Update representative availability, capacity, territory, or expertise."""
    rep = get_or_404(db, Representative, representative_id, "Representative")
    updates = payload.model_dump(exclude_unset=True)
    if updates.get("territory_id") is not None:
        get_or_404(db, Territory, updates["territory_id"], "Territory")
    for field, value in updates.items():
        setattr(rep, field, value)
    db.commit()
    return get_representative(db, rep.id)
    return _to_rep_detail(rep)
