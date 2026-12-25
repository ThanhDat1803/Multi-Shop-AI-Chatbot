from __future__ import annotations

import math

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.constants import RecordStatus
from app.core.errors import NotFoundError
from app.core.security import utc_now
from app.core.text import normalize_text
from app.models.knowledge import Policy
from app.schemas.knowledge import PolicyCreate, PolicyUpdate
from app.services.store_service import get_store_or_404


def _apply_normalized(policy: Policy) -> None:
    policy.normalized_title = normalize_text(policy.title)
    policy.normalized_content = normalize_text(policy.content)


def list_policies(
    db: Session,
    store_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: RecordStatus | None = None,
) -> tuple[list[Policy], int, int]:
    get_store_or_404(db, store_id)
    filters = [Policy.store_id == store_id]
    if status is not None:
        filters.append(Policy.status == status.value)
    normalized_q = normalize_text(search)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        filters.append(
            or_(
                Policy.normalized_title.like(pattern),
                Policy.normalized_content.like(pattern),
            )
        )

    total = db.execute(select(func.count(Policy.id)).where(*filters)).scalar_one()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    items = list(
        db.execute(
            select(Policy)
            .where(*filters)
            .order_by(Policy.updated_at.desc(), Policy.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return items, total, total_pages


def get_policy_or_404(db: Session, store_id: int, policy_id: int) -> Policy:
    get_store_or_404(db, store_id)
    stmt = select(Policy).where(Policy.id == policy_id, Policy.store_id == store_id)
    policy = db.execute(stmt).scalar_one_or_none()
    if policy is None:
        raise NotFoundError("Không tìm thấy chính sách trong cửa hàng này.")
    return policy


def create_policy(db: Session, store_id: int, payload: PolicyCreate) -> Policy:
    get_store_or_404(db, store_id)
    policy = Policy(
        store_id=store_id,
        title=payload.title.strip(),
        content=payload.content.strip(),
        status=payload.status.value,
    )
    _apply_normalized(policy)
    db.add(policy)
    db.commit()
    db.refresh(policy)
    return policy


def update_policy(
    db: Session,
    store_id: int,
    policy_id: int,
    payload: PolicyUpdate,
) -> Policy:
    policy = get_policy_or_404(db, store_id, policy_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is None:
            continue
        if field == "status":
            policy.status = value.value if isinstance(value, RecordStatus) else value
        elif isinstance(value, str):
            setattr(policy, field, value.strip())
    _apply_normalized(policy)
    policy.updated_at = utc_now()
    db.commit()
    db.refresh(policy)
    return policy


def delete_policy(db: Session, store_id: int, policy_id: int) -> None:
    policy = get_policy_or_404(db, store_id, policy_id)
    db.delete(policy)
    db.commit()
