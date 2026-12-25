from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import Channel, ConversationStatus, MessageRole, ResponseStatus, SourceType


class ChatRequest(BaseModel):
    store_id: int = Field(..., ge=1)
    message: str = Field(..., min_length=1, max_length=4000)
    conversation_id: int | None = Field(default=None, ge=1)
    channel: Channel = Channel.WEB
    external_user_id: str | None = Field(default=None, max_length=150)

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Nội dung câu hỏi không được để trống.")
        return stripped


class MessageSourceResponse(BaseModel):
    source_type: SourceType
    source_id: int | None
    title: str
    snippet: str
    page_number: int | None = None
    sheet_name: str | None = None
    price: int | None = None
    stock_quantity: int | None = None


class ChatResponse(BaseModel):
    conversation_id: int
    store_id: int
    user_message_id: int
    assistant_message_id: int
    answer: str
    response_status: ResponseStatus
    used_gemini: bool
    sources: list[MessageSourceResponse]
    created_at: datetime


class MessageResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    conversation_id: int
    role: MessageRole
    content: str
    response_status: ResponseStatus | None
    sources: list[MessageSourceResponse] = []
    created_at: datetime


class ConversationSummaryResponse(BaseModel):
    id: int
    store_id: int
    channel: Channel
    external_user_id: str | None
    title: str
    status: ConversationStatus
    message_count: int
    last_message_preview: str | None
    created_at: datetime
    updated_at: datetime


class ConversationDetailResponse(BaseModel):
    id: int
    store_id: int
    channel: Channel
    external_user_id: str | None
    title: str
    status: ConversationStatus
    created_at: datetime
    updated_at: datetime
    messages: list[MessageResponse]
