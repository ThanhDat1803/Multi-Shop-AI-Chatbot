from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.constants import RecordStatus
from app.schemas.common import PaginatedResponse
from app.schemas.knowledge import FAQCreate, FAQResponse, FAQUpdate
from app.services.faq_service import (
    create_faq,
    delete_faq,
    get_faq_or_404,
    list_faqs,
    update_faq,
)

router = APIRouter(
    prefix="/stores/{store_id}/faqs",
    tags=["faqs"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=PaginatedResponse[FAQResponse])
def get_faqs(
    store_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    status_filter: RecordStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[FAQResponse]:
    items, total, total_pages = list_faqs(
        db,
        store_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )
    return PaginatedResponse[FAQResponse](
        items=[FAQResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=FAQResponse, status_code=status.HTTP_201_CREATED)
def post_faq(
    store_id: int,
    payload: FAQCreate,
    db: Session = Depends(get_db),
) -> FAQResponse:
    faq = create_faq(db, store_id, payload)
    return FAQResponse.model_validate(faq)


@router.get("/{faq_id}", response_model=FAQResponse)
def get_faq(store_id: int, faq_id: int, db: Session = Depends(get_db)) -> FAQResponse:
    faq = get_faq_or_404(db, store_id, faq_id)
    return FAQResponse.model_validate(faq)


@router.put("/{faq_id}", response_model=FAQResponse)
def put_faq(
    store_id: int,
    faq_id: int,
    payload: FAQUpdate,
    db: Session = Depends(get_db),
) -> FAQResponse:
    faq = update_faq(db, store_id, faq_id, payload)
    return FAQResponse.model_validate(faq)


@router.patch("/{faq_id}", response_model=FAQResponse)
def patch_faq(
    store_id: int,
    faq_id: int,
    payload: FAQUpdate,
    db: Session = Depends(get_db),
) -> FAQResponse:
    faq = update_faq(db, store_id, faq_id, payload)
    return FAQResponse.model_validate(faq)


@router.delete("/{faq_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_faq(store_id: int, faq_id: int, db: Session = Depends(get_db)) -> Response:
    delete_faq(db, store_id, faq_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
