from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.core.constants import DocumentStatus


class KnowledgeChunkResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    document_id: int
    chunk_index: int
    content: str
    normalized_content: str
    page_number: int | None
    sheet_name: str | None
    created_at: datetime


class DocumentResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    file_name: str
    file_type: str
    size: int
    status: DocumentStatus
    error_message: str | None
    chunk_count: int = 0
    created_at: datetime
    updated_at: datetime


class DocumentDetailResponse(DocumentResponse):
    chunks: list[KnowledgeChunkResponse] = []


class DocumentStatusResponse(BaseModel):
    id: int
    store_id: int
    status: DocumentStatus
    error_message: str | None
    chunk_count: int
    updated_at: datetime
