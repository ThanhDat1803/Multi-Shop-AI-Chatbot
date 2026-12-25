from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, BackgroundTasks, Depends, File, Query, Response, UploadFile, status
from sqlalchemy.orm import Session, sessionmaker

from app.api.deps import get_current_admin, get_db, get_session_factory, get_upload_dir
from app.core.constants import DocumentStatus
from app.schemas.common import PaginatedResponse
from app.schemas.document import (
    DocumentDetailResponse,
    DocumentResponse,
    DocumentStatusResponse,
    KnowledgeChunkResponse,
)
from app.services.document_service import (
    create_document_from_upload,
    delete_document,
    get_document_chunk_count,
    get_document_detail,
    get_document_or_404,
    list_documents,
    prepare_reprocess,
    process_document_in_background,
)

router = APIRouter(
    prefix="/stores/{store_id}/documents",
    tags=["documents"],
    dependencies=[Depends(get_current_admin)],
)


def _to_document_response(doc, chunk_count: int) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        store_id=doc.store_id,
        file_name=doc.file_name,
        file_type=doc.file_type,
        size=doc.size,
        status=DocumentStatus(doc.status),
        error_message=doc.error_message,
        chunk_count=chunk_count,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.post("", response_model=DocumentResponse, status_code=status.HTTP_202_ACCEPTED)
async def upload_document(
    store_id: int,
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    session_factory: sessionmaker = Depends(get_session_factory),
    upload_dir: Path = Depends(get_upload_dir),
) -> DocumentResponse:
    doc = await create_document_from_upload(
        db,
        store_id,
        file,
        upload_dir=upload_dir,
    )
    background_tasks.add_task(
        process_document_in_background,
        doc.id,
        store_id,
        session_factory,
        upload_dir,
    )
    return _to_document_response(doc, chunk_count=0)


@router.get("", response_model=PaginatedResponse[DocumentResponse])
def get_documents(
    store_id: int,
    page: int = Query(default=1, ge=1),
    page_size: int = Query(default=20, ge=1, le=100),
    search: str | None = Query(default=None),
    status_filter: DocumentStatus | None = Query(default=None, alias="status"),
    db: Session = Depends(get_db),
) -> PaginatedResponse[DocumentResponse]:
    rows, total, total_pages = list_documents(
        db,
        store_id,
        page=page,
        page_size=page_size,
        search=search,
        status=status_filter,
    )
    return PaginatedResponse[DocumentResponse](
        items=[_to_document_response(doc, count) for doc, count in rows],
        total=total,
        page=page,
        page_size=page_size,
        total_pages=total_pages,
    )


@router.get("/{document_id}", response_model=DocumentDetailResponse)
def get_document(
    store_id: int,
    document_id: int,
    db: Session = Depends(get_db),
) -> DocumentDetailResponse:
    doc, chunks = get_document_detail(db, store_id, document_id)
    return DocumentDetailResponse(
        id=doc.id,
        store_id=doc.store_id,
        file_name=doc.file_name,
        file_type=doc.file_type,
        size=doc.size,
        status=DocumentStatus(doc.status),
        error_message=doc.error_message,
        chunk_count=len(chunks),
        created_at=doc.created_at,
        updated_at=doc.updated_at,
        chunks=[KnowledgeChunkResponse.model_validate(chunk) for chunk in chunks],
    )


@router.get("/{document_id}/status", response_model=DocumentStatusResponse)
def get_document_status(
    store_id: int,
    document_id: int,
    db: Session = Depends(get_db),
) -> DocumentStatusResponse:
    doc = get_document_or_404(db, store_id, document_id)
    count = get_document_chunk_count(db, store_id, doc.id)
    return DocumentStatusResponse(
        id=doc.id,
        store_id=doc.store_id,
        status=DocumentStatus(doc.status),
        error_message=doc.error_message,
        chunk_count=count,
        updated_at=doc.updated_at,
    )


@router.post(
    "/{document_id}/reprocess",
    response_model=DocumentResponse,
    status_code=status.HTTP_202_ACCEPTED,
)
def reprocess_document(
    store_id: int,
    document_id: int,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    session_factory: sessionmaker = Depends(get_session_factory),
    upload_dir: Path = Depends(get_upload_dir),
) -> DocumentResponse:
    doc = prepare_reprocess(db, store_id, document_id)
    background_tasks.add_task(
        process_document_in_background,
        doc.id,
        store_id,
        session_factory,
        upload_dir,
    )
    return _to_document_response(doc, chunk_count=0)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def remove_document(
    store_id: int,
    document_id: int,
    db: Session = Depends(get_db),
    upload_dir: Path = Depends(get_upload_dir),
) -> Response:
    delete_document(db, store_id, document_id, upload_dir=upload_dir)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
