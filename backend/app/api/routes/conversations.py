from __future__ import annotations

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db
from app.core.constants import Channel
from app.schemas.chat import ConversationDetailResponse, ConversationSummaryResponse
from app.schemas.common import PaginatedResponse
from app.services.conversation_service import (
    delete_conversation,
    get_conversation_detail,
    list_conversations,
)

router = APIRouter(
    prefix="/stores/{store_id}/conversations",
    tags=["conversations"],
    dependencies=[Depends(get_current_admin)],
)


@router.get("", response_model=PaginatedResponse[ConversationSummaryResponse])
def get_conversations(
    store_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    channel: Channel | None = Query(default=None),
    search: str | None = Query(default=None),
    db: Session = Depends(get_db),
) -> PaginatedResponse[ConversationSummaryResponse]:
    items, total, total_pages = list_conversations(
        db,
        store_id,
        page=page,
        page_size=page_size,
        channel=channel,
        search=search,
    )
    return PaginatedResponse[ConversationSummaryResponse](
        items=items,
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{conversation_id}", response_model=ConversationDetailResponse)
def get_conversation(
    store_id: int,
    conversation_id: int,
    db: Session = Depends(get_db),
) -> ConversationDetailResponse:
    return get_conversation_detail(db, store_id, conversation_id)


@router.delete("/{conversation_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_conversation(
    store_id: int,
    conversation_id: int,
    db: Session = Depends(get_db),
) -> Response:
    delete_conversation(db, store_id, conversation_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
