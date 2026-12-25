from __future__ import annotations

import httpx
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import (
    Channel,
    ConversationStatus,
    MessageRole,
    NO_DATA_RESPONSE_MESSAGE,
    ResponseStatus,
    SourceType,
)
from app.core.errors import NotFoundError
from app.core.security import utc_now
from app.core.text import format_vnd
from app.models.chat import Conversation, Message, MessageSource
from app.schemas.chat import ChatRequest, ChatResponse, MessageSourceResponse
from app.services.gemini_service import generate_grounded_answer
from app.services.retrieval_service import RetrievedItem, retrieve_store_knowledge
from app.services.store_service import get_store_or_404


def _build_conversation_title(message: str) -> str:
    cleaned = " ".join(message.strip().split())
    if len(cleaned) <= 80:
        return cleaned
    return cleaned[:77].rstrip() + "..."


def _format_product_only_answer(
    store_name: str,
    items: list[RetrievedItem],
    is_listing: bool,
) -> str:
    if is_listing:
        lines = [f"Hiện tại {store_name} đang có các sản phẩm sau:"]
        for item in items:
            meta = []
            if item.variant:
                meta.append(item.variant)
            if item.sku:
                meta.append(f"SKU: {item.sku}")
            meta_text = f" ({', '.join(meta)})" if meta else ""
            price_text = format_vnd(item.price or 0)
            stock_text = (
                f"Còn {item.stock_quantity} sản phẩm"
                if (item.stock_quantity or 0) > 0
                else "Hết hàng"
            )
            lines.append(f"- {item.title}{meta_text}: {price_text} — {stock_text}")
        return "\n".join(lines)

    if len(items) == 1:
        item = items[0]
        return f"Thông tin sản phẩm tại {store_name}:\n{item.content}"

    blocks = [f"Các sản phẩm phù hợp tại {store_name}:"]
    for idx, item in enumerate(items, start=1):
        blocks.append(f"{idx}. {item.content}")
    return "\n\n".join(blocks)


def _label_items(items: list[RetrievedItem]) -> list[tuple[str, RetrievedItem]]:
    prefixes = {
        SourceType.PRODUCT: "P",
        SourceType.FAQ: "F",
        SourceType.POLICY: "PL",
        SourceType.CHUNK: "C",
    }
    counters: dict[SourceType, int] = {}
    labeled: list[tuple[str, RetrievedItem]] = []
    for item in items:
        count = counters.get(item.source_type, 0) + 1
        counters[item.source_type] = count
        ref_id = f"{prefixes[item.source_type]}{count}"
        labeled.append((ref_id, item))
    return labeled


def _item_to_source_model(message_id: int, item: RetrievedItem) -> MessageSource:
    return MessageSource(
        message_id=message_id,
        source_type=item.source_type.value,
        chunk_id=item.source_id if item.source_type == SourceType.CHUNK else None,
        faq_id=item.source_id if item.source_type == SourceType.FAQ else None,
        product_id=item.source_id if item.source_type == SourceType.PRODUCT else None,
        policy_id=item.source_id if item.source_type == SourceType.POLICY else None,
    )


def _item_to_source_response(item: RetrievedItem) -> MessageSourceResponse:
    return MessageSourceResponse(
        source_type=item.source_type,
        source_id=item.source_id,
        title=item.title,
        snippet=item.snippet,
        page_number=item.page_number,
        sheet_name=item.sheet_name,
        price=item.price,
        stock_quantity=item.stock_quantity,
    )


def _get_or_validate_conversation(
    db: Session,
    store_id: int,
    conversation_id: int | None,
) -> Conversation | None:
    if conversation_id is None:
        return None
    conv = db.execute(
        select(Conversation).where(
            Conversation.id == conversation_id,
            Conversation.store_id == store_id,
        )
    ).scalar_one_or_none()
    if conv is None:
        raise NotFoundError("Không tìm thấy cuộc hội thoại trong cửa hàng này.")
    return conv


def handle_chat(
    db: Session,
    payload: ChatRequest,
    *,
    gemini_http_client: httpx.Client | None = None,
) -> ChatResponse:
    store = get_store_or_404(db, payload.store_id)
    existing_conv = _get_or_validate_conversation(db, store.id, payload.conversation_id)

    retrieval = retrieve_store_knowledge(db, store.id, payload.message)

    used_gemini = False
    used_items: list[RetrievedItem] = []

    if not retrieval.has_items:
        answer = NO_DATA_RESPONSE_MESSAGE
        response_status = ResponseStatus.NO_DATA
    elif retrieval.is_product_only:
        used_items = retrieval.items
        answer = _format_product_only_answer(
            store_name=store.name,
            items=used_items,
            is_listing=retrieval.is_listing_query,
        )
        response_status = ResponseStatus.SUCCESS
    else:
        labeled = _label_items(retrieval.items)
        ref_map = dict(labeled)
        # Neu Gemini loi/timeout/het han muc -> nem AppError truoc khi luu tin nhan gia
        gemini_result = generate_grounded_answer(
            store_name=store.name,
            question=payload.message,
            labeled_items=labeled,
            http_client=gemini_http_client,
        )
        used_gemini = True
        if gemini_result.is_no_data:
            answer = NO_DATA_RESPONSE_MESSAGE
            response_status = ResponseStatus.NO_DATA
            used_items = []
        else:
            answer = gemini_result.answer
            response_status = ResponseStatus.SUCCESS
            used_items = [ref_map[ref_id] for ref_id in gemini_result.used_source_ids if ref_id in ref_map]

    now = utc_now()
    if existing_conv is None:
        conv = Conversation(
            store_id=store.id,
            channel=payload.channel.value if isinstance(payload.channel, Channel) else str(payload.channel),
            external_user_id=payload.external_user_id,
            title=_build_conversation_title(payload.message),
            status=ConversationStatus.ACTIVE.value,
        )
        db.add(conv)
        db.flush()
    else:
        conv = existing_conv
        conv.updated_at = now

    user_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.USER.value,
        content=payload.message,
        response_status=None,
    )
    assistant_msg = Message(
        conversation_id=conv.id,
        role=MessageRole.ASSISTANT.value,
        content=answer,
        response_status=response_status.value,
    )
    db.add_all([user_msg, assistant_msg])
    db.flush()

    source_rows = [_item_to_source_model(assistant_msg.id, item) for item in used_items]
    if source_rows:
        db.add_all(source_rows)

    db.commit()
    db.refresh(assistant_msg)

    return ChatResponse(
        conversation_id=conv.id,
        store_id=store.id,
        user_message_id=user_msg.id,
        assistant_message_id=assistant_msg.id,
        answer=answer,
        response_status=response_status,
        used_gemini=used_gemini,
        sources=[_item_to_source_response(item) for item in used_items],
        created_at=assistant_msg.created_at,
    )
