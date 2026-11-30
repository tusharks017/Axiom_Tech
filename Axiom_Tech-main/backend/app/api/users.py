"""Admin-only user & role management routes."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.common import ErrorResponse, PaginatedResponse, SortOrder
from app.schemas.user import UserRead, UserUpdate
from app.services.common import get_or_404, paginate_and_sort

router = APIRouter(prefix="/users", tags=["users"])


@router.get(
    "",
    response_model=PaginatedResponse[UserRead],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List all user accounts (Admin only)",
)
def list_users(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    role: UserRole | None = Query(default=None),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> PaginatedResponse[UserRead]:
    query = db.query(User)
    if role is not None:
        query = query.filter(User.role == role)
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(User.full_name.ilike(term), User.email.ilike(term)))

    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=User.created_at,
        sort_order=SortOrder.DESC,
    )
    return PaginatedResponse[UserRead](
        items=[UserRead.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.patch(
    "/{user_id}",
    response_model=UserRead,
    responses={
        401: {"model": ErrorResponse},
        403: {"model": ErrorResponse},
        404: {"model": ErrorResponse},
    },
    summary="Update a user's role, name, or active status (Admin only)",
)
def update_user(
    user_id: uuid.UUID,
    payload: UserUpdate,
    db: Session = Depends(get_db),
    _admin: User = Depends(require_roles(UserRole.ADMIN)),
) -> UserRead:
    user = get_or_404(db, User, user_id, "User")
    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(user, field, value)
    db.commit()
    db.refresh(user)
    return UserRead.model_validate(user)
