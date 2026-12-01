"""REST API routes for Products."""

from __future__ import annotations

from fastapi import APIRouter, Depends, Query, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.models.product import Product
from app.schemas.common import PaginatedResponse, SortOrder
from app.schemas.product import ProductCreate, ProductRead
from app.services.common import paginate_and_sort

router = APIRouter(prefix="/products", tags=["products"])


@router.get(
    "",
    response_model=PaginatedResponse[ProductRead],
    summary="List pharmaceutical products",
)
def list_products(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=50, ge=1, le=100),
    is_active: bool | None = Query(default=True),
    therapeutic_area: str | None = Query(default=None, min_length=1, max_length=255),
    search: str | None = Query(default=None, min_length=1, max_length=255),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductRead]:
    query = db.query(Product)
    if is_active is not None:
        query = query.filter(Product.is_active == is_active)
    if therapeutic_area:
        query = query.filter(Product.therapeutic_area.ilike(f"%{therapeutic_area.strip()}%"))
    if search:
        term = f"%{search.strip()}%"
        query = query.filter(or_(Product.name.ilike(term), Product.category.ilike(term)))

    rows, total, total_pages = paginate_and_sort(
        query,
        page=page,
        page_size=page_size,
        sort_column=Product.name,
        sort_order=SortOrder.ASC,
    )
    return PaginatedResponse[ProductRead](
        items=[ProductRead.model_validate(r) for r in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post(
    "",
    response_model=ProductRead,
    status_code=status.HTTP_201_CREATED,
    summary="Create a new product",
)
def create_product(
    payload: ProductCreate,
    db: Session = Depends(get_db),
) -> ProductRead:
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return ProductRead.model_validate(product)
