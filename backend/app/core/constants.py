from __future__ import annotations

from enum import Enum


class StoreStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class RecordStatus(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"


class DocumentStatus(str, Enum):
    PROCESSING = "PROCESSING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


class Channel(str, Enum):
    WEB = "WEB"
    ZALO = "ZALO"


class ConversationStatus(str, Enum):
    ACTIVE = "ACTIVE"
    CLOSED = "CLOSED"


class MessageRole(str, Enum):
    USER = "USER"
    ASSISTANT = "ASSISTANT"


class ResponseStatus(str, Enum):
    SUCCESS = "SUCCESS"
    NO_DATA = "NO_DATA"
    ERROR = "ERROR"


class SourceType(str, Enum):
    CHUNK = "CHUNK"
    FAQ = "FAQ"
    PRODUCT = "PRODUCT"
    POLICY = "POLICY"


ALLOWED_UPLOAD_EXTENSIONS = frozenset({".pdf", ".docx", ".txt", ".xlsx"})
MAX_UPLOAD_SIZE_BYTES = 10 * 1024 * 1024

NO_DATA_RESPONSE_MESSAGE = (
    "Hiện tại cửa hàng chưa có thông tin phù hợp để trả lời câu hỏi này"
)
