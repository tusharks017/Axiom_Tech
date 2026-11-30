"""Business logic for Organization management."""

from __future__ import annotations

import uuid

from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.models.enums import OrganizationType
from app.models.organization import Organization
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.organization import (
    OrganizationCreate,
    OrganizationRead,
    OrganizationSortBy,
)
from app.services.common import get_or_404, paginate_and_sort, record_audit_log

_ORG_SORT_COLUMNS = {
    OrganizationSortBy.CREATED_AT: Organization.created_at,
    OrganizationSortBy.UPDATED_AT: Organization.updated_at,
    OrganizationSortBy.NAME: Organization.name,
    OrganizationSortBy.TYPE: Organization.type,
    OrganizationSortBy.HEADQUARTERS_COUNTRY: Organization.headquarters_country,
}


def create_organization(db: Session, payload: OrganizationCreate) -> OrganizationRead:
    """Create a new pharmaceutical / life-sciences organization."""
    org = Organization(**payload.model_dump())
    db.add(org)
    db.flush()

    record_audit_log(
        db,
        action="organization.created",
        entity_type="organization",
        entity_id=org.id,
        new_values={"name": org.name, "type": org.type.value},
    )

    db.commit()
    db.refresh(org)
    return OrganizationRead.model_validate(org)


def list_organizations(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 25,
    org_type: OrganizationType | None = None,
    country: str | None = None,
    search: str | None = None,
    sort_by: OrganizationSortBy = OrganizationSortBy.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
) -> PaginatedResponse[OrganizationRead]:
    """List organizations with optional filtering, search, sorting, and pagination."""
    query = db.query(Organization)

    if org_type is not None:
        query = query.filter(Organization.type == org_type)
    if country:
        query = query.filter(Organization.headquarters_country.ilike(country.strip()))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Organization.name.ilike(term),
                Organization.industry_segment.ilike(term),
                Organization.headquarters_city.ilike(term),
            )
        )

    sort_col = _ORG_SORT_COLUMNS[sort_by]
    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=sort_col,
        sort_order=sort_order,
    )

    return PaginatedResponse[OrganizationRead](
        items=[OrganizationRead.model_validate(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_organization(db: Session, organization_id: uuid.UUID) -> OrganizationRead:
    """Retrieve a single organization by ID."""
    org = get_or_404(db, Organization, organization_id, "Organization")
    return OrganizationRead.model_validate(org)
