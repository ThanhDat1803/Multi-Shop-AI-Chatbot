from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import httpx
import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.core.errors import UnauthorizedError
from app.core.security import decode_access_token
from app.models.admin import Admin

bearer_scheme = HTTPBearer(auto_error=False)


def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def get_session_factory() -> sessionmaker:
    return SessionLocal


def get_upload_dir() -> Path:
    return get_settings().resolved_upload_dir


def get_gemini_http_client() -> httpx.Client | None:
    return None


def get_current_admin(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Admin:
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise UnauthorizedError("Bạn cần đăng nhập để thực hiện thao tác này.")

    try:
        payload = decode_access_token(credentials.credentials)
    except jwt.ExpiredSignatureError as exc:
        raise UnauthorizedError("Phiên đăng nhập đã hết hạn. Vui lòng đăng nhập lại.") from exc
    except jwt.InvalidTokenError as exc:
        raise UnauthorizedError("Mã xác thực không hợp lệ.") from exc

    subject = payload.get("sub")
    if subject is None or not str(subject).isdigit():
        raise UnauthorizedError("Mã xác thực không hợp lệ.")

    admin = db.get(Admin, int(subject))
    if admin is None or not admin.is_active:
        raise UnauthorizedError("Tài khoản quản trị không tồn tại hoặc đã bị khóa.")
    return admin
