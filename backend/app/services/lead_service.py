"""Business logic for Lead management."""

from __future__ import annotations

import uuid
from datetime import datetime, timezone

from sqlalchemy import or_
from sqlalchemy.orm import Session, joinedload, selectinload

from app.core.exceptions import ConflictError, NotFoundError
from app.models.assignment import Assignment
from app.models.enums import AssignmentMethod, LeadPriority, LeadSource, LeadStatus
from app.models.lead import Lead
from app.models.organization import Organization
from app.models.product import Product
from app.models.representative import Representative
from app.schemas.common import MessageResponse, PaginatedResponse, SortOrder
from app.schemas.lead import (
    AssignedRepresentativeSummary,
    LeadBrief,
    LeadCreate,
    LeadDetail,
    LeadSortBy,
    LeadUpdate,
)
from app.services.common import get_or_404, paginate_and_sort, record_audit_log

_LEAD_SORT_COLUMNS = {
    LeadSortBy.CREATED_AT: Lead.created_at,
    LeadSortBy.UPDATED_AT: Lead.updated_at,
    LeadSortBy.FIRST_NAME: Lead.first_name,
    LeadSortBy.LAST_NAME: Lead.last_name,
    LeadSortBy.ESTIMATED_VALUE: Lead.estimated_value,
    LeadSortBy.STATUS: Lead.status,
    LeadSortBy.PRIORITY: Lead.priority,
    LeadSortBy.ENGAGEMENT_SCORE: Lead.engagement_score,
}


def _resolve_products(db: Session, product_ids: list[uuid.UUID]) -> list[Product]:
    if not product_ids:
        return []
    unique_ids = list(dict.fromkeys(product_ids))
    products = db.query(Product).filter(Product.id.in_(unique_ids)).all()
    found_ids = {p.id for p in products}
    missing = [str(pid) for pid in unique_ids if pid not in found_ids]
    if missing:
        raise NotFoundError("Product", ", ".join(missing))
    return products


def _to_lead_detail(lead: Lead) -> LeadDetail:
    rep_summary = None
    if lead.assigned_representative is not None:
        rep = lead.assigned_representative
        rep_summary = AssignedRepresentativeSummary(
            id=rep.id,
            user_id=rep.user_id,
            full_name=rep.user.full_name if rep.user else None,
            email=rep.user.email if rep.user else None,
            territory_id=rep.territory_id,
            is_available=rep.is_available,
        )

    detail = LeadDetail.model_validate(lead)
    detail.assigned_representative_summary = rep_summary
    return detail


def _to_lead_brief(lead: Lead) -> LeadBrief:
    return LeadBrief(
        id=lead.id,
        first_name=lead.first_name,
        last_name=lead.last_name,
        email=lead.email,
        job_title=lead.job_title,
        organization_id=lead.organization_id,
        organization_name=lead.organization.name if lead.organization else None,
        country=lead.country,
        source=lead.source,
        status=lead.status,
        priority=lead.priority,
        therapeutic_area=lead.therapeutic_area,
        estimated_value=lead.estimated_value,
        ai_qualification_score=lead.ai_qualification_score,
        ai_conversion_probability=lead.ai_conversion_probability,
        assigned_representative_id=lead.assigned_representative_id,
        created_at=lead.created_at,
        updated_at=lead.updated_at,
    )


def _load_lead_detail_or_404(db: Session, lead_id: uuid.UUID) -> Lead:
    lead = (
        db.query(Lead)
        .options(
            joinedload(Lead.organization),
            selectinload(Lead.products),
            joinedload(Lead.assigned_representative).joinedload(Representative.user),
        )
        .filter(Lead.id == lead_id)
        .first()
    )
    if lead is None:
        raise NotFoundError("Lead", lead_id)
    return lead


def create_lead(
    db: Session,
    payload: LeadCreate,
    *,
    assigned_representative_id: uuid.UUID | None = None,
    assigned_by_id: uuid.UUID | None = None,
) -> LeadDetail:
    """Create a new lead record without fabricating AI/ML outputs."""
    if payload.organization_id is not None:
        get_or_404(db, Organization, payload.organization_id, "Organization")

    products = _resolve_products(db, payload.product_ids)

    representative = None
    if assigned_representative_id is not None:
        representative = get_or_404(
            db, Representative, assigned_representative_id, "Representative"
        )
        if representative.current_active_leads >= representative.max_active_leads:
            active_count = (
                db.query(Assignment)
                .filter(
                    Assignment.representative_id == representative.id,
                    Assignment.is_active.is_(True),
                )
                .count()
            )
            if active_count < representative.current_active_leads:
                representative.current_active_leads = active_count
            if representative.current_active_leads >= representative.max_active_leads:
                raise ConflictError("Cannot create a lead because your workload is at capacity.")

    data = payload.model_dump(exclude={"product_ids"})
    if payload.consent_marketing or payload.consent_data_processing:
        data["consent_date"] = datetime.now(timezone.utc)

    lead = Lead(**data)
    lead.products = products
    if representative is not None:
        lead.assigned_representative_id = representative.id
        lead.status = LeadStatus.ASSIGNED
    db.add(lead)
    db.flush()

    if representative is not None:
        assignment = Assignment(
            lead_id=lead.id,
            representative_id=representative.id,
            assigned_by_id=assigned_by_id,
            method=AssignmentMethod.MANUAL,
            reason="Lead created by the representative",
            is_active=True,
        )
        db.add(assignment)
        representative.current_active_leads += 1
        db.flush()

    record_audit_log(
        db,
        action="lead.created",
        entity_type="lead",
        entity_id=lead.id,
        new_values={
            "email": lead.email,
            "status": lead.status.value,
            "priority": lead.priority.value,
            "source": lead.source.value,
        },
    )

    db.commit()
    loaded = _load_lead_detail_or_404(db, lead.id)
    return _to_lead_detail(loaded)


def list_leads(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 25,
    status: LeadStatus | None = None,
    priority: LeadPriority | None = None,
    source: LeadSource | None = None,
    therapeutic_area: str | None = None,
    country: str | None = None,
    organization_id: uuid.UUID | None = None,
    assigned_representative_id: uuid.UUID | None = None,
    search: str | None = None,
    sort_by: LeadSortBy = LeadSortBy.CREATED_AT,
    sort_order: SortOrder = SortOrder.DESC,
) -> PaginatedResponse[LeadBrief]:
    """List leads with filtering, search, sorting, and pagination."""
    query = db.query(Lead).options(joinedload(Lead.organization))

    if status is not None:
        query = query.filter(Lead.status == status)
    if priority is not None:
        query = query.filter(Lead.priority == priority)
    if source is not None:
        query = query.filter(Lead.source == source)
    if therapeutic_area:
        query = query.filter(Lead.therapeutic_area.ilike(f"%{therapeutic_area.strip()}%"))
    if country:
        query = query.filter(Lead.country.ilike(country.strip()))
    if organization_id is not None:
        query = query.filter(Lead.organization_id == organization_id)
    if assigned_representative_id is not None:
        query = query.filter(
            Lead.assigned_representative_id == assigned_representative_id
        )
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Lead.first_name.ilike(term),
                Lead.last_name.ilike(term),
                Lead.email.ilike(term),
                Lead.job_title.ilike(term),
                Lead.therapeutic_area.ilike(term),
            )
        )

    sort_col = _LEAD_SORT_COLUMNS[sort_by]
    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=sort_col,
        sort_order=sort_order,
    )

    return PaginatedResponse[LeadBrief](
        items=[_to_lead_brief(row) for row in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


def get_lead(db: Session, lead_id: uuid.UUID) -> LeadDetail:
    """Retrieve a single lead with organization, products, and assigned rep."""
    lead = _load_lead_detail_or_404(db, lead_id)
    return _to_lead_detail(lead)


def update_lead(db: Session, lead_id: uuid.UUID, payload: LeadUpdate) -> LeadDetail:
    """Update an existing lead's attributes and optional product associations."""
    lead = _load_lead_detail_or_404(db, lead_id)
    updates = payload.model_dump(exclude_unset=True)

    if "organization_id" in updates and updates["organization_id"] is not None:
        get_or_404(db, Organization, updates["organization_id"], "Organization")

    product_ids = updates.pop("product_ids", None)
    if product_ids is not None:
        lead.products = _resolve_products(db, product_ids)

    old_values = {
        field: (
            getattr(lead, field).value
            if hasattr(getattr(lead, field), "value")
            else getattr(lead, field)
        )
        for field in updates
    }

    for field, value in updates.items():
        setattr(lead, field, value)

    if (lead.consent_marketing or lead.consent_data_processing) and lead.consent_date is None:
        lead.consent_date = datetime.now(timezone.utc)

    new_values = {
        field: (
            getattr(lead, field).value
            if hasattr(getattr(lead, field), "value")
            else getattr(lead, field)
        )
        for field in updates
    }
    for key, val in list(old_values.items()):
        if isinstance(val, uuid.UUID):
            old_values[key] = str(val)
    for key, val in list(new_values.items()):
        if isinstance(val, uuid.UUID):
            new_values[key] = str(val)

    record_audit_log(
        db,
        action="lead.updated",
        entity_type="lead",
        entity_id=lead.id,
        old_values=old_values or None,
        new_values=new_values or None,
    )
    if "status" in updates and old_values.get("status") != new_values.get("status"):
        record_audit_log(
            db,
            action="lead.status_changed",
            entity_type="lead",
            entity_id=lead.id,
            old_values={"status": old_values.get("status")},
            new_values={"status": new_values.get("status")},
        )

    db.commit()
    loaded = _load_lead_detail_or_404(db, lead.id)
    return _to_lead_detail(loaded)


def delete_lead(db: Session, lead_id: uuid.UUID) -> MessageResponse:
    """Delete a lead and record an audit trail entry."""
    lead = get_or_404(db, Lead, lead_id, "Lead")

    record_audit_log(
        db,
        action="lead.deleted",
        entity_type="lead",
        entity_id=lead.id,
        old_values={"email": lead.email, "status": lead.status.value},
    )

    db.delete(lead)
    db.commit()
    return MessageResponse(
        message="Lead deleted successfully.",
        detail=str(lead_id),
    )
