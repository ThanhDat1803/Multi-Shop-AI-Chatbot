from __future__ import annotations

import logging
from datetime import datetime, timezone

import pytest
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.constants import DocumentStatus
from app.core.logging import SecretMaskingFilter
from app.core.text import normalize_text
from app.models import Document, KnowledgeChunk, Store


def test_normalize_text_vietnamese() -> None:
    assert normalize_text("Điện thoại Đỏ - Phiên bản đặc biệt!") == "dien thoai do phien ban dac biet"
    assert normalize_text("   Đổi   trả   trong  7  ngày.  ") == "doi tra trong 7 ngay"
    assert normalize_text(None) == ""
    assert normalize_text("   ") == ""
    assert normalize_text("SKU-AB_123/PRO") == "sku ab 123 pro"


def test_sqlite_foreign_keys_enabled(db_session: Session) -> None:
    fk_value = db_session.execute(text("PRAGMA foreign_keys")).scalar_one()
    assert fk_value == 1

    # Them document voi store_id khong ton tai phai bao loi khoa ngoai
    bad_doc = Document(
        store_id=99999,
        file_name="test.txt",
        stored_name="uuid-bad.txt",
        file_type="txt",
        size=10,
        status=DocumentStatus.PROCESSING.value,
    )
    db_session.add(bad_doc)
    with pytest.raises(IntegrityError):
        db_session.commit()
    db_session.rollback()


def test_document_delete_cascades_chunks(db_session: Session) -> None:
    store = Store(name="Cửa hàng Cascade")
    db_session.add(store)
    db_session.flush()

    doc = Document(
        store_id=store.id,
        file_name="huong-dan.txt",
        stored_name="uuid-1234.txt",
        file_type="txt",
        size=128,
        status=DocumentStatus.COMPLETED.value,
    )
    db_session.add(doc)
    db_session.flush()

    chunk = KnowledgeChunk(
        store_id=store.id,
        document_id=doc.id,
        chunk_index=0,
        content="Nội dung thử nghiệm",
        normalized_content=normalize_text("Nội dung thử nghiệm"),
    )
    db_session.add(chunk)
    db_session.commit()

    # Xoa truc tiep bang SQL de xac minh SQLite ON DELETE CASCADE hoat dong
    doc_id = doc.id
    db_session.execute(text("DELETE FROM documents WHERE id = :id"), {"id": doc_id})
    db_session.commit()

    remaining = db_session.execute(
        text("SELECT COUNT(*) FROM knowledge_chunks WHERE document_id = :id"),
        {"id": doc_id},
    ).scalar_one()
    assert remaining == 0


def test_timestamps_are_utc(db_session: Session) -> None:
    store = Store(name="Cửa hàng UTC")
    db_session.add(store)
    db_session.commit()
    db_session.expire_all()

    loaded = db_session.get(Store, store.id)
    assert loaded is not None
    assert isinstance(loaded.created_at, datetime)
    assert loaded.created_at.tzinfo == timezone.utc
    assert loaded.updated_at.tzinfo == timezone.utc


def test_secret_masking_filter() -> None:
    flt = SecretMaskingFilter(extra_secrets=("super-secret-jwt-key-123",))
    record = logging.LogRecord(
        name="test",
        level=logging.ERROR,
        pathname=__file__,
        lineno=1,
        msg="Failed key=AIzaSySecretKey1234567890 token=Bearer abc.def.ghi extra=super-secret-jwt-key-123",
        args=(),
        exc_info=None,
    )
    flt.filter(record)
    message = record.getMessage()
    assert "AIzaSySecretKey1234567890" not in message
    assert "abc.def.ghi" not in message
    assert "super-secret-jwt-key-123" not in message
    assert "[REDACTED" in message
