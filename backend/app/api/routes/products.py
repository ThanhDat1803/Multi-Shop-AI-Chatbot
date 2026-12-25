from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.constants import RecordStatus
from app.schemas.common import PaginatedResponse
from app.schemas.knowledge import ProductCreate, ProductResponse, ProductUpdate
from app.services.product_service import (
    create_product,
    delete_product,
    get_product_or_404,
    list_products,
    update_product,
)

router = APIRouter(
    prefix="/stores/{store_id}/products",
    tags=["products"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=PaginatedResponse[ProductResponse])
def get_products(
    store_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    category: str | None = Query(default=None),
    status_filter: RecordStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ProductResponse]:
    items, total, total_pages = list_products(
        db,
        store_id,
        page=page,
        page_size=page_size,
        search=search,
        category=category,
        status=status_filter,
    )
    return PaginatedResponse[ProductResponse](
        items=[ProductResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=ProductResponse, status_code=status.HTTP_201_CREATED)
def post_product(
    store_id: int,
    payload: ProductCreate,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = create_product(db, store_id, payload)
    return ProductResponse.model_validate(product)


@router.get("/{product_id}", response_model=ProductResponse)
def get_product(store_id: int, product_id: int, db: Session = Depends(get_db)) -> ProductResponse:
    product = get_product_or_404(db, store_id, product_id)
    return ProductResponse.model_validate(product)


@router.put("/{product_id}", response_model=ProductResponse)
def put_product(
    store_id: int,
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = update_product(db, store_id, product_id, payload)
    return ProductResponse.model_validate(product)


@router.patch("/{product_id}", response_model=ProductResponse)
def patch_product(
    store_id: int,
    product_id: int,
    payload: ProductUpdate,
    db: Session = Depends(get_db),
) -> ProductResponse:
    product = update_product(db, store_id, product_id, payload)
    return ProductResponse.model_validate(product)


@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_product(store_id: int, product_id: int, db: Session = Depends(get_db)) -> Response:
    delete_product(db, store_id, product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
