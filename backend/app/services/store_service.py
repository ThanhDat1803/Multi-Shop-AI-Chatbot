from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import StoreStatus
from app.core.errors import NotFoundError
from app.core.security import utc_now
from app.models.store import Store
from app.schemas.store import StoreCreate, StoreUpdate


def list_stores(
    db: Session,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: StoreStatus | None = None,
) -> tuple[list[Store], int, int]:
    filters = [Store.deleted_at.is_(None)]
    if status is not None:
        filters.append(Store.status == status.value)
    if search and search.strip():
        pattern = f"%{search.strip()}%"
        filters.append(Store.name.ilike(pattern))

    count_stmt = select(func.count(Store.id)).where(*filters)
    total = db.execute(count_stmt).scalar_one()

    total_pages = math.ceil(total / page_size) if total > 0 else 0
    offset = (page - 1) * page_size

    items_stmt = (
        select(Store)
        .where(*filters)
        .order_by(Store.created_at.desc(), Store.id.desc())
        .offset(offset)
        .limit(page_size)
    )
    items = list(db.execute(items_stmt).scalars().all())
    return items, total, total_pages


def get_store_or_404(db: Session, store_id: int) -> Store:
    stmt = select(Store).where(Store.id == store_id, Store.deleted_at.is_(None))
    store = db.execute(stmt).scalar_one_or_none()
    if store is None:
        raise NotFoundError("Không tìm thấy cửa hàng.")
    return store


def create_store(db: Session, payload: StoreCreate) -> Store:
    store = Store(
        name=payload.name.strip(),
        description=payload.description.strip(),
        address=payload.address.strip(),
        opening_hours=payload.opening_hours.strip(),
        phone=payload.phone.strip(),
        status=payload.status.value,
        deleted_at=None,
    )
    db.add(store)
    db.commit()
    db.refresh(store)
    return store


def update_store(db: Session, store_id: int, payload: StoreUpdate) -> Store:
    store = get_store_or_404(db, store_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is None:
            continue
        if field == "status":
            setattr(store, field, value.value if isinstance(value, StoreStatus) else value)
        elif isinstance(value, str):
            setattr(store, field, value.strip())
        else:
            setattr(store, field, value)
    store.updated_at = utc_now()
    db.commit()
    db.refresh(store)
    return store


def soft_delete_store(db: Session, store_id: int) -> None:
    store = get_store_or_404(db, store_id)
    now = utc_now()
    store.deleted_at = now
    store.status = StoreStatus.INACTIVE.value
    store.updated_at = now
    db.commit()
