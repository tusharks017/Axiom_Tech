"""Compliance audit log query routes (Admin & Manager only)."""

from __future__ import annotations

import uuid

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import require_roles
from app.models.audit_log import AuditLog
from app.models.enums import UserRole
from app.models.user import User
from app.schemas.audit_log import AuditLogRead
from app.schemas.common import ErrorResponse, PaginatedResponse, SortOrder
from app.services.common import paginate_and_sort

router = APIRouter(prefix="/audit-logs", tags=["compliance"])


@router.get(
    "",
    response_model=PaginatedResponse[AuditLogRead],
    responses={401: {"model": ErrorResponse}, 403: {"model": ErrorResponse}},
    summary="List compliance audit log entries (Admin & Manager only)",
)
def list_audit_logs(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=25, ge=1, le=100),
    action: str | None = Query(default=None, min_length=1, max_length=255),
    entity_type: str | None = Query(default=None, min_length=1, max_length=100),
    entity_id: uuid.UUID | None = Query(default=None),
    db: Session = Depends(get_db),
    _user: User = Depends(require_roles(UserRole.ADMIN, UserRole.MANAGER)),
) -> PaginatedResponse[AuditLogRead]:
    query = db.query(AuditLog)
    if action:
        query = query.filter(AuditLog.action.ilike(f"%{action.strip()}%"))
    if entity_type:
        query = query.filter(AuditLog.entity_type == entity_type.strip())
    if entity_id is not None:
        query = query.filter(AuditLog.entity_id == entity_id)

    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=AuditLog.created_at,
        sort_order=SortOrder.DESC,
    )
    return PaginatedResponse[AuditLogRead](
        items=[AuditLogRead.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )
