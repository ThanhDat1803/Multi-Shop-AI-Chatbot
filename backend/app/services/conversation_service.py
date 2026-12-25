from __future__ import annotations

import math

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.constants import Channel, ConversationStatus, MessageRole, ResponseStatus, SourceType
from app.core.errors import NotFoundError
from app.models.chat import Conversation, Message, MessageSource
from app.models.document import Document, KnowledgeChunk
from app.models.knowledge import FAQ, Policy, Product
from app.schemas.chat import (
    ConversationDetailResponse,
    ConversationSummaryResponse,
    MessageResponse,
    MessageSourceResponse,
)
from app.services.store_service import get_store_or_404


def _truncate(text: str | None, max_len: int = 120) -> str | None:
    if not text:
        return None
    cleaned = " ".join(text.strip().split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def list_conversations(
    db: Session,
    store_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    channel: Channel | None = None,
    search: str | None = None,
) -> tuple[list[ConversationSummaryResponse], int, int]:
    get_store_or_404(db, store_id)
    filters = [Conversation.store_id == store_id]
    if channel is not None:
        filters.append(Conversation.channel == channel.value)
    if search and search.strip():
        filters.append(Conversation.title.ilike(f"%{search.strip()}%"))

    total = db.execute(select(func.count(Conversation.id)).where(*filters)).scalar_one()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    convs = list(
        db.execute(
            select(Conversation)
            .where(*filters)
            .order_by(Conversation.updated_at.desc(), Conversation.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    if not convs:
        return [], total, total_pages

    conv_ids = [c.id for c in convs]
    count_rows = db.execute(
        select(Message.conversation_id, func.count(Message.id))
        .where(Message.conversation_id.in_(conv_ids))
        .group_by(Message.conversation_id)
    ).all()
    msg_counts = {conv_id: count for conv_id, count in count_rows}

    latest_subq = (
        select(Message.conversation_id, func.max(Message.id).label("max_id"))
        .where(Message.conversation_id.in_(conv_ids))
        .group_by(Message.conversation_id)
        .subquery()
    )
    latest_rows = db.execute(
        select(Message.conversation_id, Message.content).join(
            latest_subq, Message.id == latest_subq.c.max_id
        )
    ).all()
    latest_map = {conv_id: content for conv_id, content in latest_rows}

    items = [
        ConversationSummaryResponse(
            id=conv.id,
            store_id=conv.store_id,
            channel=Channel(conv.channel),
            external_user_id=conv.external_user_id,
            title=conv.title,
            status=ConversationStatus(conv.status),
            message_count=msg_counts.get(conv.id, 0),
            last_message_preview=_truncate(latest_map.get(conv.id)),
            created_at=conv.created_at,
            updated_at=conv.updated_at,
        )
        for conv in convs
    ]
    return items, total, total_pages


def _enrich_sources(
    db: Session,
    store_id: int,
    source_rows: list[MessageSource],
) -> dict[int, list[MessageSourceResponse]]:
    if not source_rows:
        return {}

    chunk_ids = {s.chunk_id for s in source_rows if s.chunk_id is not None}
    faq_ids = {s.faq_id for s in source_rows if s.faq_id is not None}
    product_ids = {s.product_id for s in source_rows if s.product_id is not None}
    policy_ids = {s.policy_id for s in source_rows if s.policy_id is not None}

    chunk_map: dict[int, tuple[KnowledgeChunk, str]] = {}
    if chunk_ids:
        rows = db.execute(
            select(KnowledgeChunk, Document.file_name)
            .join(Document, KnowledgeChunk.document_id == Document.id)
            .where(
                KnowledgeChunk.id.in_(chunk_ids),
                KnowledgeChunk.store_id == store_id,
            )
        ).all()
        chunk_map = {chunk.id: (chunk, doc_name) for chunk, doc_name in rows}

    faq_map: dict[int, FAQ] = {}
    if faq_ids:
        rows = db.execute(
            select(FAQ).where(FAQ.id.in_(faq_ids), FAQ.store_id == store_id)
        ).scalars().all()
        faq_map = {f.id: f for f in rows}

    product_map: dict[int, Product] = {}
    if product_ids:
        rows = db.execute(
            select(Product).where(Product.id.in_(product_ids), Product.store_id == store_id)
        ).scalars().all()
        product_map = {p.id: p for p in rows}

    policy_map: dict[int, Policy] = {}
    if policy_ids:
        rows = db.execute(
            select(Policy).where(Policy.id.in_(policy_ids), Policy.store_id == store_id)
        ).scalars().all()
        policy_map = {p.id: p for p in rows}

    grouped: dict[int, list[MessageSourceResponse]] = {}
    for row in source_rows:
        stype = SourceType(row.source_type)
        resp: MessageSourceResponse
        if stype == SourceType.CHUNK:
            entry = chunk_map.get(row.chunk_id) if row.chunk_id is not None else None
            if entry is not None:
                chunk, doc_name = entry
                title = doc_name
                if chunk.page_number is not None:
                    title = f"{doc_name} (Trang {chunk.page_number})"
                elif chunk.sheet_name:
                    title = f"{doc_name} (Sheet {chunk.sheet_name})"
                resp = MessageSourceResponse(
                    source_type=stype,
                    source_id=chunk.id,
                    title=title,
                    snippet=_truncate(chunk.content, 240) or "",
                    page_number=chunk.page_number,
                    sheet_name=chunk.sheet_name,
                )
            else:
                resp = MessageSourceResponse(
                    source_type=stype,
                    source_id=None,
                    title="Tài liệu đã bị xóa",
                    snippet="",
                )
        elif stype == SourceType.FAQ:
            faq = faq_map.get(row.faq_id) if row.faq_id is not None else None
            resp = (
                MessageSourceResponse(
                    source_type=stype,
                    source_id=faq.id,
                    title=faq.question,
                    snippet=_truncate(faq.answer, 240) or "",
                )
                if faq is not None
                else MessageSourceResponse(
                    source_type=stype,
                    source_id=None,
                    title="FAQ đã bị xóa",
                    snippet="",
                )
            )
        elif stype == SourceType.PRODUCT:
            prod = product_map.get(row.product_id) if row.product_id is not None else None
            resp = (
                MessageSourceResponse(
                    source_type=stype,
                    source_id=prod.id,
                    title=prod.name,
                    snippet=_truncate(prod.description, 240) or "",
                    price=prod.price,
                    stock_quantity=prod.stock_quantity,
                )
                if prod is not None
                else MessageSourceResponse(
                    source_type=stype,
                    source_id=None,
                    title="Sản phẩm đã bị xóa",
                    snippet="",
                )
            )
        else:
            policy = policy_map.get(row.policy_id) if row.policy_id is not None else None
            resp = (
                MessageSourceResponse(
                    source_type=stype,
                    source_id=policy.id,
                    title=policy.title,
                    snippet=_truncate(policy.content, 240) or "",
                )
                if policy is not None
                else MessageSourceResponse(
                    source_type=stype,
                    source_id=None,
                    title="Chính sách đã bị xóa",
                    snippet="",
                )
            )
        grouped.setdefault(row.message_id, []).append(resp)
    return grouped


def get_conversation_detail(
    db: Session,
    store_id: int,
    conversation_id: int,
) -> ConversationDetailResponse:
    get_store_or_404(db, store_id)
    conv = db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.store_id == store_id,
        )
    ).scalar_one_or_none()
    if conv is None:
        raise NotFoundError("Không tìm thấy cuộc hội thoại trong cửa hàng này.")

    messages = list(
        db.execute(
            select(Message)
            .where(Message.conversation_id == conv.id)
            .order_by(Message.created_at.asc(), Message.id.asc())
        )
        .scalars()
        .all()
    )
    msg_ids = [m.id for m in messages]
    source_rows: list[MessageSource] = []
    if msg_ids:
        source_rows = list(
            db.execute(
                select(MessageSource)
                .where(MessageSource.message_id.in_(msg_ids))
                .order_by(MessageSource.id.asc())
            )
            .scalars()
            .all()
        )
    sources_map = _enrich_sources(db, store_id, source_rows)

    return ConversationDetailResponse(
        id=conv.id,
        store_id=conv.store_id,
        channel=Channel(conv.channel),
        external_user_id=conv.external_user_id,
        title=conv.title,
        status=ConversationStatus(conv.status),
        created_at=conv.created_at,
        updated_at=conv.updated_at,
        messages=[
            MessageResponse(
                id=msg.id,
                conversation_id=msg.conversation_id,
                role=MessageRole(msg.role),
                content=msg.content,
                response_status=ResponseStatus(msg.response_status) if msg.response_status else None,
                sources=sources_map.get(msg.id, []),
                created_at=msg.created_at,
            )
            for msg in messages
        ],
    )


def delete_conversation(db: Session, store_id: int, conversation_id: int) -> None:
    get_store_or_404(db, store_id)
    conv = db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.store_id == store_id,
        )
    ).scalar_one_or_none()
    if conv is None:
        raise NotFoundError("Không tìm thấy cuộc hội thoại trong cửa hàng này.")
    db.delete(conv)
    db.commit()
