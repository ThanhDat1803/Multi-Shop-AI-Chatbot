from __future__ import annotations

from datetime import datetime, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.constants import DocumentStatus, StoreStatus
from app.models.chat import Conversation, Message
from app.models.document import Document, KnowledgeChunk
from app.models.knowledge import FAQ, Policy, Product
from app.models.store import Store
from app.schemas.dashboard import (
    DailyActivityPoint,
    DashboardSummaryResponse,
    SystemStatusResponse,
)
from app.services.store_service import get_store_or_404


def get_dashboard_summary(
    db: Session,
    *,
    store_id: int | None = None,
) -> DashboardSummaryResponse:
    settings = get_settings()

    if store_id is not None:
        get_store_or_404(db, store_id)
        store_ids_filter = [store_id]
    else:
        store_ids_filter = list(
            db.execute(select(Store.id).where(Store.deleted_at.is_(None))).scalars().all()
        )

    total_stores = db.execute(
        select(func.count(Store.id)).where(Store.deleted_at.is_(None))
    ).scalar_one()
    active_stores = db.execute(
        select(func.count(Store.id)).where(
            Store.deleted_at.is_(None),
            Store.status == StoreStatus.ACTIVE.value,
        )
    ).scalar_one()

    if store_ids_filter:
        total_docs = db.execute(
            select(func.count(Document.id)).where(Document.store_id.in_(store_ids_filter))
        ).scalar_one()
        completed_docs = db.execute(
            select(func.count(Document.id)).where(
                Document.store_id.in_(store_ids_filter),
                Document.status == DocumentStatus.COMPLETED.value,
            )
        ).scalar_one()
        processing_docs = db.execute(
            select(func.count(Document.id)).where(
                Document.store_id.in_(store_ids_filter),
                Document.status == DocumentStatus.PROCESSING.value,
            )
        ).scalar_one()
        failed_docs = db.execute(
            select(func.count(Document.id)).where(
                Document.store_id.in_(store_ids_filter),
                Document.status == DocumentStatus.FAILED.value,
            )
        ).scalar_one()
        total_chunks = db.execute(
            select(func.count(KnowledgeChunk.id)).where(
                KnowledgeChunk.store_id.in_(store_ids_filter)
            )
        ).scalar_one()
        total_faqs = db.execute(
            select(func.count(FAQ.id)).where(FAQ.store_id.in_(store_ids_filter))
        ).scalar_one()
        total_products = db.execute(
            select(func.count(Product.id)).where(Product.store_id.in_(store_ids_filter))
        ).scalar_one()
        total_policies = db.execute(
            select(func.count(Policy.id)).where(Policy.store_id.in_(store_ids_filter))
        ).scalar_one()
        total_conversations = db.execute(
            select(func.count(Conversation.id)).where(
                Conversation.store_id.in_(store_ids_filter)
            )
        ).scalar_one()
        total_messages = db.execute(
            select(func.count(Message.id))
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(Conversation.store_id.in_(store_ids_filter))
        ).scalar_one()
    else:
        total_docs = completed_docs = processing_docs = failed_docs = 0
        total_chunks = total_faqs = total_products = total_policies = 0
        total_conversations = total_messages = 0

    today_utc = datetime.now(timezone.utc).date()
    start_date = today_utc - timedelta(days=6)
    start_dt = datetime(start_date.year, start_date.month, start_date.day, tzinfo=timezone.utc)

    conv_by_day: dict[str, int] = {}
    msg_by_day: dict[str, int] = {}
    if store_ids_filter:
        conv_dates = db.execute(
            select(Conversation.created_at).where(
                Conversation.store_id.in_(store_ids_filter),
                Conversation.created_at >= start_dt,
            )
        ).scalars().all()
        for dt in conv_dates:
            key = dt.astimezone(timezone.utc).date().isoformat()
            conv_by_day[key] = conv_by_day.get(key, 0) + 1

        msg_dates = db.execute(
            select(Message.created_at)
            .join(Conversation, Message.conversation_id == Conversation.id)
            .where(
                Conversation.store_id.in_(store_ids_filter),
                Message.created_at >= start_dt,
            )
        ).scalars().all()
        for dt in msg_dates:
            key = dt.astimezone(timezone.utc).date().isoformat()
            msg_by_day[key] = msg_by_day.get(key, 0) + 1

    seven_day_activity = [
        DailyActivityPoint(
            date=(start_date + timedelta(days=offset)).isoformat(),
            conversations=conv_by_day.get((start_date + timedelta(days=offset)).isoformat(), 0),
            messages=msg_by_day.get((start_date + timedelta(days=offset)).isoformat(), 0),
        )
        for offset in range(7)
    ]

    return DashboardSummaryResponse(
        store_id=store_id,
        total_stores=total_stores,
        active_stores=active_stores,
        total_documents=total_docs,
        completed_documents=completed_docs,
        processing_documents=processing_docs,
        failed_documents=failed_docs,
        total_chunks=total_chunks,
        total_faqs=total_faqs,
        total_products=total_products,
        total_policies=total_policies,
        total_conversations=total_conversations,
        total_messages=total_messages,
        system_status=SystemStatusResponse(
            database="ok",
            gemini_configured=bool(settings.gemini_api_key.strip()),
            gemini_model=settings.gemini_model,
        ),
        seven_day_activity=seven_day_activity,
    )
