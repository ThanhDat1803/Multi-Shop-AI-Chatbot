from __future__ import annotations

import sys

from app.core.config import get_settings
from app.core.database import SessionLocal
from app.services.auth_service import ensure_admin_exists


def main() -> int:
    settings = get_settings()
    if not settings.admin_username.strip() or not settings.admin_password:
        print(
            "Thiếu ADMIN_USERNAME hoặc ADMIN_PASSWORD trong tệp .env. "
            "Vui lòng cấu hình trước khi chạy script.",
            file=sys.stderr,
        )
        return 1

    with SessionLocal() as db:
        admin, created = ensure_admin_exists(
            db=db,
            username=settings.admin_username,
            password=settings.admin_password,
            full_name=settings.admin_full_name,
        )

    if created:
        print(f"Đã tạo tài khoản quản trị '{admin.username}'.")
    else:
        print(f"Tài khoản quản trị '{admin.username}' đã tồn tại, bỏ qua.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
