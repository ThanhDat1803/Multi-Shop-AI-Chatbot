from __future__ import annotations

import logging
import math
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings
from app.core.constants import DocumentStatus
from app.core.errors import AppError, NotFoundError
from app.core.security import utc_now
from app.models.document import Document, KnowledgeChunk
from app.services.chunking_service import build_chunks_from_sections
from app.services.file_storage import (
    delete_stored_file,
    generate_stored_name,
    resolve_stored_path,
    sanitize_display_filename,
    save_uploaded_bytes,
    validate_extension,
    validate_file_content,
)
from app.services.parsers import DocumentParseError, parse_document
from app.services.store_service import get_store_or_404

logger = logging.getLogger(__name__)

_READ_CHUNK_SIZE = 1024 * 1024  # 1 MB


async def read_upload_with_limit(upload_file: UploadFile, max_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while True:
        chunk = await upload_file.read(_READ_CHUNK_SIZE)
        if not chunk:
            break
        total += len(chunk)
        if total > max_bytes:
            raise AppError(
                code="PAYLOAD_TOO_LARGE",
                message=f"Dung lượng tệp vượt quá giới hạn tối đa {max_bytes // (1024 * 1024)} MB.",
                status_code=413,
            )
        chunks.append(chunk)
    return b"".join(chunks)


async def create_document_from_upload(
    db: Session,
    store_id: int,
    upload_file: UploadFile,
    *,
    upload_dir: Path | None = None,
) -> Document:
    get_store_or_404(db, store_id)
    settings = get_settings()

    display_name = sanitize_display_filename(upload_file.filename)
    ext = validate_extension(display_name)
    data = await read_upload_with_limit(upload_file, settings.max_upload_size_bytes)
    validate_file_content(ext, data)

    stored_name = generate_stored_name(ext)
    save_uploaded_bytes(stored_name, data, upload_dir=upload_dir)

    doc = Document(
        store_id=store_id,
        file_name=display_name,
        stored_name=stored_name,
        file_type=ext.lstrip("."),
        size=len(data),
        status=DocumentStatus.PROCESSING.value,
        error_message=None,
    )
    try:
        db.add(doc)
        db.commit()
        db.refresh(doc)
    except Exception:
        db.rollback()
        delete_stored_file(stored_name, upload_dir=upload_dir)
        raise
    return doc


def process_document_in_background(
    document_id: int,
    store_id: int,
    session_factory: sessionmaker,
    upload_dir: Path | None = None,
) -> None:
    """Xu ly tai lieu o nen: trich xuat van ban, chia doan va cap nhat trang thai."""
    with session_factory() as db:
        doc = db.execute(
            select(Document).where(Document.id == document_id, Document.store_id == store_id)
        ).scalar_one_or_none()
        if doc is None:
            return

        try:
            file_path = resolve_stored_path(doc.stored_name, upload_dir=upload_dir)
            if not file_path.is_file():
                raise DocumentParseError("Không tìm thấy tệp tài liệu trên hệ thống lưu trữ.")

            sections = parse_document(file_path, doc.file_type)
            drafts = build_chunks_from_sections(sections)
            if not drafts:
                raise DocumentParseError("Không trích xuất được đoạn văn bản hợp lệ nào từ tài liệu.")

            db.execute(
                delete(KnowledgeChunk).where(
                    KnowledgeChunk.document_id == doc.id,
                    KnowledgeChunk.store_id == store_id,
                )
            )
            chunk_rows = [
                KnowledgeChunk(
                    store_id=store_id,
                    document_id=doc.id,
                    chunk_index=draft.chunk_index,
                    content=draft.content,
                    normalized_content=draft.normalized_content,
                    page_number=draft.page_number,
                    sheet_name=draft.sheet_name,
                )
                for draft in drafts
            ]
            db.add_all(chunk_rows)
            doc.status = DocumentStatus.COMPLETED.value
            doc.error_message = None
            doc.updated_at = utc_now()
            db.commit()
        except DocumentParseError as exc:
            db.rollback()
            _mark_document_failed(db, document_id, store_id, str(exc))
        except Exception as exc:
            db.rollback()
            logger.exception("Unexpected error processing document id=%s: %s", document_id, type(exc).__name__)
            _mark_document_failed(
                db,
                document_id,
                store_id,
                "Đã xảy ra lỗi khi xử lý tài liệu. Vui lòng thử lại hoặc kiểm tra tệp nguồn.",
            )


def _mark_document_failed(db: Session, document_id: int, store_id: int, message: str) -> None:
    doc = db.execute(
        select(Document).where(Document.id == document_id, Document.store_id == store_id)
    ).scalar_one_or_none()
    if doc is None:
        return
    doc.status = DocumentStatus.FAILED.value
    doc.error_message = message
    doc.updated_at = utc_now()
    db.commit()


def _get_chunk_counts(db: Session, store_id: int, document_ids: list[int]) -> dict[int, int]:
    if not document_ids:
        return {}
    rows = db.execute(
        select(KnowledgeChunk.document_id, func.count(KnowledgeChunk.id))
        .where(
            KnowledgeChunk.store_id == store_id,
            KnowledgeChunk.document_id.in_(document_ids),
        )
        .group_by(KnowledgeChunk.document_id)
    ).all()
    return {doc_id: count for doc_id, count in rows}


def list_documents(
    db: Session,
    store_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    status: DocumentStatus | None = None,
) -> tuple[list[tuple[Document, int]], int, int]:
    get_store_or_404(db, store_id)
    filters = [Document.store_id == store_id]
    if status is not None:
        filters.append(Document.status == status.value)
    if search and search.strip():
        filters.append(Document.file_name.ilike(f"%{search.strip()}%"))

    total = db.execute(select(func.count(Document.id)).where(*filters)).scalar_one()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    docs = list(
        db.execute(
            select(Document)
            .where(*filters)
            .order_by(Document.created_at.desc(), Document.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    counts = _get_chunk_counts(db, store_id, [doc.id for doc in docs])
    return [(doc, counts.get(doc.id, 0)) for doc in docs], total, total_pages


def get_document_or_404(db: Session, store_id: int, document_id: int) -> Document:
    get_store_or_404(db, store_id)
    doc = db.execute(
        select(Document).where(Document.id == document_id, Document.store_id == store_id)
    ).scalar_one_or_none()
    if doc is None:
        raise NotFoundError("Không tìm thấy tài liệu trong cửa hàng này.")
    return doc


def get_document_detail(
    db: Session,
    store_id: int,
    document_id: int,
) -> tuple[Document, list[KnowledgeChunk]]:
    doc = get_document_or_404(db, store_id, document_id)
    chunks = list(
        db.execute(
            select(KnowledgeChunk)
            .where(
                KnowledgeChunk.document_id == doc.id,
                KnowledgeChunk.store_id == store_id,
            )
            .order_by(KnowledgeChunk.chunk_index.asc())
        )
        .scalars()
        .all()
    )
    return doc, chunks


def get_document_chunk_count(db: Session, store_id: int, document_id: int) -> int:
    return db.execute(
        select(func.count(KnowledgeChunk.id)).where(
            KnowledgeChunk.store_id == store_id,
            KnowledgeChunk.document_id == document_id,
        )
    ).scalar_one()


def prepare_reprocess(db: Session, store_id: int, document_id: int) -> Document:
    doc = get_document_or_404(db, store_id, document_id)
    db.execute(
        delete(KnowledgeChunk).where(
            KnowledgeChunk.document_id == doc.id,
            KnowledgeChunk.store_id == store_id,
        )
    )
    doc.status = DocumentStatus.PROCESSING.value
    doc.error_message = None
    doc.updated_at = utc_now()
    db.commit()
    db.refresh(doc)
    return doc


def delete_document(
    db: Session,
    store_id: int,
    document_id: int,
    *,
    upload_dir: Path | None = None,
) -> None:
    doc = get_document_or_404(db, store_id, document_id)
    stored_name = doc.stored_name
    db.delete(doc)
    db.commit()
    delete_stored_file(stored_name, upload_dir=upload_dir)
