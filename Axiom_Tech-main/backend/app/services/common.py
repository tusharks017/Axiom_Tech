"""Shared service helpers — pagination, sorting, lookup, and audit logging."""

from __future__ import annotations

import math
import uuid
from typing import Any, TypeVar

from sqlalchemy import asc, desc
from sqlalchemy.orm import Query, Session

from app.core.exceptions import NotFoundError
from app.models.audit_log import AuditLog
from app.schemas.common import SortOrder

ModelT = TypeVar("ModelT")


def get_or_404(
    db: Session,
    model: type[ModelT],
    entity_id: uuid.UUID,
    resource_name: str,
) -> ModelT:
    """Fetch a single entity by primary key or raise NotFoundError."""
    instance = db.get(model, entity_id)
    if instance is None:
        raise NotFoundError(resource_name, entity_id)
    return instance


def paginate_and_sort(
    query: Query,
    *,
    page: int,
    page_size: int,
    sort_column: Any,
    sort_order: SortOrder,
) -> tuple[list[Any], int, int]:
    """Apply total count, sorting, and offset/limit pagination to a query."""
    total = query.count()
    order_fn = asc if sort_order == SortOrder.ASC else desc
    total_pages = math.ceil(total / page_size) if total > 0 else 0

    items = (
        query.order_by(order_fn(sort_column))
        .offset((page - 1) * page_size)
        .limit(page_size)
        .all()
    )
    return items, total, total_pages


def record_audit_log(
    db: Session,
    *,
    action: str,
    entity_type: str,
    entity_id: uuid.UUID | None = None,
    old_values: dict[str, Any] | None = None,
    new_values: dict[str, Any] | None = None,
    user_id: uuid.UUID | None = None,
) -> AuditLog:
    """Stage an audit log entry within the current database transaction."""
    entry = AuditLog(
        user_id=user_id,
        action=action,
        entity_type=entity_type,
        entity_id=entity_id,
        old_values=old_values,
        new_values=new_values,
    )
    db.add(entry)
    return entry
