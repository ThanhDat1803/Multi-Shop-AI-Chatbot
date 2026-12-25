from __future__ import annotations

import math

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.constants import RecordStatus
from app.core.errors import NotFoundError
from app.core.security import utc_now
from app.core.text import normalize_text
from app.models.knowledge import FAQ
from app.schemas.knowledge import FAQCreate, FAQUpdate
from app.services.store_service import get_store_or_404


def _apply_normalized(faq: FAQ) -> None:
    faq.normalized_question = normalize_text(faq.question)
    faq.normalized_answer = normalize_text(faq.answer)


def list_faqs(
    db: Session,
    store_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: RecordStatus | None = None,
) -> tuple[list[FAQ], int, int]:
    get_store_or_404(db, store_id)
    filters = [FAQ.store_id == store_id]
    if status is not None:
        filters.append(FAQ.status == status.value)
    normalized_q = normalize_text(search)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        filters.append(
            or_(
                FAQ.normalized_question.like(pattern),
                FAQ.normalized_answer.like(pattern),
            )
        )

    total = db.execute(select(func.count(FAQ.id)).where(*filters)).scalar_one()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    items = list(
        db.execute(
            select(FAQ)
            .where(*filters)
            .order_by(FAQ.updated_at.desc(), FAQ.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return items, total, total_pages


def get_faq_or_404(db: Session, store_id: int, faq_id: int) -> FAQ:
    get_store_or_404(db, store_id)
    stmt = select(FAQ).where(FAQ.id == faq_id, FAQ.store_id == store_id)
    faq = db.execute(stmt).scalar_one_or_none()
    if faq is None:
        raise NotFoundError("Không tìm thấy FAQ trong cửa hàng này.")
    return faq


def create_faq(db: Session, store_id: int, payload: FAQCreate) -> FAQ:
    get_store_or_404(db, store_id)
    faq = FAQ(
        store_id=store_id,
        question=payload.question.strip(),
        answer=payload.answer.strip(),
        status=payload.status.value,
    )
    _apply_normalized(faq)
    db.add(faq)
    db.commit()
    db.refresh(faq)
    return faq


def update_faq(db: Session, store_id: int, faq_id: int, payload: FAQUpdate) -> FAQ:
    faq = get_faq_or_404(db, store_id, faq_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is None:
            continue
        if field == "status":
            faq.status = value.value if isinstance(value, RecordStatus) else value
        elif isinstance(value, str):
            setattr(faq, field, value.strip())
    _apply_normalized(faq)
    faq.updated_at = utc_now()
    db.commit()
    db.refresh(faq)
    return faq


def delete_faq(db: Session, store_id: int, faq_id: int) -> None:
    faq = get_faq_or_404(db, store_id, faq_id)
    db.delete(faq)
    db.commit()
