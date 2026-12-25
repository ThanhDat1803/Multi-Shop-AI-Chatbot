from __future__ import annotations

from pydantic import BaseModel


class SystemStatusResponse(BaseModel):
    database: str
    gemini_configured: bool
    gemini_model: str


class DailyActivityPoint(BaseModel):
    date: str
    conversations: int
    messages: int


class DashboardSummaryResponse(BaseModel):
    store_id: int | None
    total_stores: int
    active_stores: int
    total_documents: int
    completed_documents: int
    processing_documents: int
    failed_documents: int
    total_chunks: int
    total_faqs: int
    total_products: int
    total_policies: int
    total_conversations: int
    total_messages: int
    system_status: SystemStatusResponse
    seven_day_activity: list[DailyActivityPoint]
