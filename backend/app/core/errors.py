from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger(__name__)


class AppError(Exception):
    """Loi nghiep vu co ma loi va thong bao tieng Viet thong nhat."""

    def __init__(
        self,
        code: str,
        message: str,
        status_code: int = status.HTTP_400_BAD_REQUEST,
        details: Any = None,
    ) -> None:
        super().__init__(message)
        self.code = code
        self.message = message
        self.status_code = status_code
        self.details = details


class UnauthorizedError(AppError):
    def __init__(self, message: str = "Bạn cần đăng nhập để thực hiện thao tác này.") -> None:
        super().__init__(
            code="UNAUTHORIZED",
            message=message,
            status_code=status.HTTP_401_UNAUTHORIZED,
        )


class ForbiddenError(AppError):
    def __init__(self, message: str = "Bạn không có quyền thực hiện thao tác này.") -> None:
        super().__init__(
            code="FORBIDDEN",
            message=message,
            status_code=status.HTTP_403_FORBIDDEN,
        )


class NotFoundError(AppError):
    def __init__(self, message: str = "Không tìm thấy dữ liệu yêu cầu.") -> None:
        super().__init__(
            code="NOT_FOUND",
            message=message,
            status_code=status.HTTP_404_NOT_FOUND,
        )


class ConflictError(AppError):
    def __init__(self, message: str = "Dữ liệu bị trùng lặp hoặc xung đột.") -> None:
        super().__init__(
            code="CONFLICT",
            message=message,
            status_code=status.HTTP_409_CONFLICT,
        )


class ValidationAppError(AppError):
    def __init__(
        self,
        message: str = "Dữ liệu gửi lên không hợp lệ.",
        details: Any = None,
    ) -> None:
        super().__init__(
            code="VALIDATION_ERROR",
            message=message,
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            details=details,
        )


def build_error_payload(code: str, message: str, details: Any = None) -> dict[str, Any]:
    return {
        "error": {
            "code": code,
            "message": message,
            "details": details,
        }
    }


def _http_status_to_message(status_code: int) -> tuple[str, str]:
    mapping = {
        400: ("BAD_REQUEST", "Yêu cầu không hợp lệ."),
        401: ("UNAUTHORIZED", "Bạn cần đăng nhập để thực hiện thao tác này."),
        403: ("FORBIDDEN", "Bạn không có quyền thực hiện thao tác này."),
        404: ("NOT_FOUND", "Không tìm thấy tài nguyên yêu cầu."),
        405: ("METHOD_NOT_ALLOWED", "Phương thức HTTP không được hỗ trợ."),
        409: ("CONFLICT", "Dữ liệu bị xung đột."),
        413: ("PAYLOAD_TOO_LARGE", "Dung lượng tệp vượt quá giới hạn cho phép."),
    }
    return mapping.get(status_code, ("HTTP_ERROR", "Đã xảy ra lỗi khi xử lý yêu cầu."))


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(AppError)
    async def handle_app_error(_: Request, exc: AppError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content=build_error_payload(exc.code, exc.message, exc.details),
        )

    @app.exception_handler(RequestValidationError)
    async def handle_validation_error(_: Request, exc: RequestValidationError) -> JSONResponse:
        formatted = [
            {
                "field": ".".join(str(part) for part in err.get("loc", []) if part != "body"),
                "message": err.get("msg", "Giá trị không hợp lệ."),
                "type": err.get("type", "value_error"),
            }
            for err in exc.errors()
        ]
        return JSONResponse(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            content=build_error_payload(
                code="VALIDATION_ERROR",
                message="Dữ liệu gửi lên không hợp lệ. Vui lòng kiểm tra lại.",
                details=formatted,
            ),
        )

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(_: Request, exc: StarletteHTTPException) -> JSONResponse:
        code, default_message = _http_status_to_message(exc.status_code)
        detail = exc.detail if isinstance(exc.detail, str) else default_message
        if detail in {"Not Found", "Method Not Allowed", "Not authenticated"}:
            detail = default_message
        return JSONResponse(
            status_code=exc.status_code,
            content=build_error_payload(code=code, message=detail),
        )

    @app.exception_handler(Exception)
    async def handle_unexpected_error(_: Request, exc: Exception) -> JSONResponse:
        logger.exception("Unhandled server error: %s", type(exc).__name__)
        return JSONResponse(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            content=build_error_payload(
                code="INTERNAL_SERVER_ERROR",
                message="Hệ thống đang gặp sự cố. Vui lòng thử lại sau.",
            ),
        )
