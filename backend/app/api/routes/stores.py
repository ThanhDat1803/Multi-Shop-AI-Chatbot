from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.constants import StoreStatus
from app.schemas.common import PaginatedResponse
from app.schemas.store import StoreCreate, StoreResponse, StoreUpdate
from app.services.store_service import (
    create_store,
    get_store_or_404,
    list_stores,
    soft_delete_store,
    update_store,
)

router = APIRouter(
    prefix="/stores",
    tags=["stores"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=PaginatedResponse[StoreResponse])
def get_stores(
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    status_filter: StoreStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[StoreResponse]:
    items, total, total_pages = list_stores(
        db,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )
    return PaginatedResponse[StoreResponse](
        items=[StoreResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=StoreResponse, status_code=status.HTTP_201_CREATED)
def post_store(payload: StoreCreate, db: Session = Depends(get_db)) -> StoreResponse:
    store = create_store(db, payload)
    return StoreResponse.model_validate(store)


@router.get("/{store_id}", response_model=StoreResponse)
def get_store(store_id: int, db: Session = Depends(get_db)) -> StoreResponse:
    store = get_store_or_404(db, store_id)
    return StoreResponse.model_validate(store)


@router.put("/{store_id}", response_model=StoreResponse)
def put_store(
    store_id: int,
    payload: StoreUpdate,
    db: Session = Depends(get_db),
) -> StoreResponse:
    store = update_store(db, store_id, payload)
    return StoreResponse.model_validate(store)


@router.patch("/{store_id}", response_model=StoreResponse)
def patch_store(
    store_id: int,
    payload: StoreUpdate,
    db: Session = Depends(get_db),
) -> StoreResponse:
    store = update_store(db, store_id, payload)
    return StoreResponse.model_validate(store)


@router.delete("/{store_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_store(store_id: int, db: Session = Depends(get_db)) -> Response:
    soft_delete_store(db, store_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
