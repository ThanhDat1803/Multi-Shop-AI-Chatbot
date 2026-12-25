from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import RecordStatus


def _require_non_empty(value: str, label: str) -> str:
    stripped = value.strip()
    if not stripped:
        raise ValueError(f"{label} không được để trống.")
    return stripped


# === FAQ ===
class FAQCreate(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    answer: str = Field(..., min_length=1, max_length=10000)
    status: RecordStatus = RecordStatus.ACTIVE

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str) -> str:
        return _require_non_empty(value, "Câu hỏi")

    @field_validator("answer")
    @classmethod
    def validate_answer(cls, value: str) -> str:
        return _require_non_empty(value, "Câu trả lời")


class FAQUpdate(BaseModel):
    question: str | None = Field(default=None, min_length=1, max_length=2000)
    answer: str | None = Field(default=None, min_length=1, max_length=10000)
    status: RecordStatus | None = None

    @field_validator("question")
    @classmethod
    def validate_question(cls, value: str | None) -> str | None:
        return None if value is None else _require_non_empty(value, "Câu hỏi")

    @field_validator("answer")
    @classmethod
    def validate_answer(cls, value: str | None) -> str | None:
        return None if value is None else _require_non_empty(value, "Câu trả lời")


class FAQResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    question: str
    answer: str
    normalized_question: str
    normalized_answer: str
    status: RecordStatus
    created_at: datetime
    updated_at: datetime


# === Product ===
class ProductCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=255)
    sku: str = Field(default="", max_length=100)
    brand: str = Field(default="", max_length=150)
    model: str = Field(default="", max_length=150)
    variant: str = Field(default="", max_length=150)
    category: str = Field(default="", max_length=150)
    description: str = Field(default="", max_length=10000)
    price: int = Field(..., ge=0, description="Giá sản phẩm tính theo số nguyên VND")
    stock_quantity: int = Field(default=0, ge=0)
    status: RecordStatus = RecordStatus.ACTIVE

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        return _require_non_empty(value, "Tên sản phẩm")


class ProductUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=255)
    sku: str | None = Field(default=None, max_length=100)
    brand: str | None = Field(default=None, max_length=150)
    model: str | None = Field(default=None, max_length=150)
    variant: str | None = Field(default=None, max_length=150)
    category: str | None = Field(default=None, max_length=150)
    description: str | None = Field(default=None, max_length=10000)
    price: int | None = Field(default=None, ge=0)
    stock_quantity: int | None = Field(default=None, ge=0)
    status: RecordStatus | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        return None if value is None else _require_non_empty(value, "Tên sản phẩm")


class ProductResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    name: str
    sku: str
    brand: str
    model: str
    variant: str
    category: str
    description: str
    price: int
    stock_quantity: int
    normalized_name: str
    normalized_sku: str
    normalized_brand: str
    normalized_model: str
    normalized_variant: str
    normalized_category: str
    normalized_description: str
    status: RecordStatus
    created_at: datetime
    updated_at: datetime


# === Policy ===
class PolicyCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=255)
    content: str = Field(..., min_length=1, max_length=20000)
    status: RecordStatus = RecordStatus.ACTIVE

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str) -> str:
        return _require_non_empty(value, "Tiêu đề chính sách")

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str) -> str:
        return _require_non_empty(value, "Nội dung chính sách")


class PolicyUpdate(BaseModel):
    title: str | None = Field(default=None, min_length=1, max_length=255)
    content: str | None = Field(default=None, min_length=1, max_length=20000)
    status: RecordStatus | None = None

    @field_validator("title")
    @classmethod
    def validate_title(cls, value: str | None) -> str | None:
        return None if value is None else _require_non_empty(value, "Tiêu đề chính sách")

    @field_validator("content")
    @classmethod
    def validate_content(cls, value: str | None) -> str | None:
        return None if value is None else _require_non_empty(value, "Nội dung chính sách")


class PolicyResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    store_id: int
    title: str
    content: str
    normalized_title: str
    normalized_content: str
    status: RecordStatus
    created_at: datetime
    updated_at: datetime
