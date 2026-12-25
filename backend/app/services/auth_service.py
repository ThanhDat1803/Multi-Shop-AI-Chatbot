from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.errors import UnauthorizedError
from app.core.security import create_access_token, hash_password, verify_password
from app.models.admin import Admin


def get_admin_by_username(db: Session, username: str) -> Admin | None:
    cleaned = username.strip()
    if not cleaned:
        return None
    stmt = select(Admin).where(Admin.username == cleaned)
    return db.execute(stmt).scalar_one_or_none()


def authenticate_admin(db: Session, username: str, password: str) -> tuple[Admin, str, int]:
    admin = get_admin_by_username(db, username)
    if admin is None or not verify_password(password, admin.password_hash):
        raise UnauthorizedError("Tên đăng nhập hoặc mật khẩu không chính xác.")
    if not admin.is_active:
        raise UnauthorizedError("Tài khoản quản trị đã bị khóa.")
    access_token, expires_in = create_access_token(
        subject=str(admin.id),
        extra_claims={"username": admin.username},
    )
    return admin, access_token, expires_in


def ensure_admin_exists(
    db: Session,
    username: str,
    password: str,
    full_name: str = "Quản trị viên hệ thống",
) -> tuple[Admin, bool]:
    existing = get_admin_by_username(db, username)
    if existing is not None:
        return existing, False
    admin = Admin(
        username=username.strip(),
        password_hash=hash_password(password),
        full_name=full_name.strip(),
        is_active=True,
    )
    db.add(admin)
    db.commit()
    db.refresh(admin)
    return admin, True
