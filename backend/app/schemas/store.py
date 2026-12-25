from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.core.constants import StoreStatus


class StoreCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    description: str = Field(default="", max_length=2000)
    address: str = Field(default="", max_length=500)
    opening_hours: str = Field(default="", max_length=255)
    phone: str = Field(default="", max_length=50)
    status: StoreStatus = StoreStatus.ACTIVE

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("Tên cửa hàng không được để trống.")
        return stripped


class StoreUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=200)
    description: str | None = Field(default=None, max_length=2000)
    address: str | None = Field(default=None, max_length=500)
    opening_hours: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=50)
    status: StoreStatus | None = None

    @field_validator("name")
    @classmethod
    def validate_name(cls, value: str | None) -> str | None:
        if value is None:
            return None
        stripped = value.strip()
        if not stripped:
            raise ValueError("Tên cửa hàng không được để trống.")
        return stripped


class StoreResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str
    address: str
    opening_hours: str
    phone: str
    status: StoreStatus
    deleted_at: datetime | None
    created_at: datetime
    updated_at: datetime
