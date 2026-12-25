from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.constants import RecordStatus
from app.schemas.common import PaginatedResponse
from app.schemas.knowledge import PolicyCreate, PolicyResponse, PolicyUpdate
from app.services.policy_service import (
    create_policy,
    delete_policy,
    get_policy_or_404,
    list_policies,
    update_policy,
)

router = APIRouter(
    prefix="/stores/{store_id}/policies",
    tags=["policies"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=PaginatedResponse[PolicyResponse])
def get_policies(
    store_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    status_filter: RecordStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[PolicyResponse]:
    items, total, total_pages = list_policies(
        db,
        store_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )
    return PaginatedResponse[PolicyResponse](
        items=[PolicyResponse.model_validate(item) for item in items],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.post("", response_model=PolicyResponse, status_code=status.HTTP_201_CREATED)
def post_policy(
    store_id: int,
    payload: PolicyCreate,
    db: Session = Depends(get_db),
) -> PolicyResponse:
    policy = create_policy(db, store_id, payload)
    return PolicyResponse.model_validate(policy)


@router.get("/{policy_id}", response_model=PolicyResponse)
def get_policy(store_id: int, policy_id: int, db: Session = Depends(get_db)) -> PolicyResponse:
    policy = get_policy_or_404(db, store_id, policy_id)
    return PolicyResponse.model_validate(policy)


@router.put("/{policy_id}", response_model=PolicyResponse)
def put_policy(
    store_id: int,
    policy_id: int,
    payload: PolicyUpdate,
    db: Session = Depends(get_db),
) -> PolicyResponse:
    policy = update_policy(db, store_id, policy_id, payload)
    return PolicyResponse.model_validate(policy)


@router.patch("/{policy_id}", response_model=PolicyResponse)
def patch_policy(
    store_id: int,
    policy_id: int,
    payload: PolicyUpdate,
    db: Session = Depends(get_db),
) -> PolicyResponse:
    policy = update_policy(db, store_id, policy_id, payload)
    return PolicyResponse.model_validate(policy)


@router.delete("/{policy_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_policy(store_id: int, policy_id: int, db: Session = Depends(get_db)) -> Response:
    delete_policy(db, store_id, policy_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
