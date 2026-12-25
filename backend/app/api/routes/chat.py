from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps import get_current_admin, get_db, get_gemini_http_client
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import handle_chat

router = APIRouter(
    prefix="/chat",
    tags=["chat"],
    dependencies=[Depends(get_current_admin)],
)


@router.post("", response_model=ChatResponse)
def post_chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    gemini_http_client: httpx.Client | None = Depends(get_gemini_http_client),
) -> ChatResponse:
    return handle_chat(db, payload, gemini_http_client=gemini_http_client)
