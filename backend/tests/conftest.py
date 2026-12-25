from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_db, get_session_factory, get_upload_dir
from app.core.config import get_settings
from app.core.database import create_db_engine
from app.core.security import hash_password
from app.main import create_app
from app.models import Admin, Base


@pytest.fixture(autouse=True)
def isolate_test_settings(monkeypatch: pytest.MonkeyPatch) -> Generator[None, None, None]:
    monkeypatch.setenv("JWT_SECRET_KEY", "pytest-isolated-secret-key-at-least-32-bytes")
    monkeypatch.setenv("GEMINI_API_KEY", "")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    get_settings.cache_clear()
    yield
    get_settings.cache_clear()


@pytest.fixture()
def db_session_factory(tmp_path: Path) -> Generator[sessionmaker, None, None]:
    db_file = tmp_path / "test_app.db"
    test_engine = create_db_engine(f"sqlite:///{db_file.as_posix()}")
    Base.metadata.create_all(bind=test_engine)
    TestingSessionLocal = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
        future=True,
    )
    try:
        yield TestingSessionLocal
    finally:
        test_engine.dispose()


@pytest.fixture()
def db_session(db_session_factory: sessionmaker) -> Generator[Session, None, None]:
    session = db_session_factory()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture()
def upload_dir(tmp_path: Path) -> Path:
    path = tmp_path / "uploads"
    path.mkdir(parents=True, exist_ok=True)
    return path


@pytest.fixture()
def client(
    db_session: Session,
    db_session_factory: sessionmaker,
    upload_dir: Path,
) -> Generator[TestClient, None, None]:
    app = create_app()

    def override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_session_factory] = lambda: db_session_factory
    app.dependency_overrides[get_upload_dir] = lambda: upload_dir
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture()
def admin_user(db_session: Session) -> Admin:
    admin = Admin(
        username="admin",
        password_hash=hash_password("Admin@12345"),
        full_name="Quản trị viên Test",
        is_active=True,
    )
    db_session.add(admin)
    db_session.commit()
    db_session.refresh(admin)
    return admin


@pytest.fixture()
def auth_headers(client: TestClient, admin_user: Admin) -> dict[str, str]:
    response = client.post(
        "/api/auth/login",
        json={"username": admin_user.username, "password": "Admin@12345"},
    )
    assert response.status_code == 200
    token = response.json()["access_token"]
    return {"Authorization": f"Bearer {token}"}
