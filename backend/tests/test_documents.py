from __future__ import annotations

import io
from pathlib import Path

import docx
import openpyxl
from fastapi.testclient import TestClient
from pypdf import PdfWriter
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models import Document, KnowledgeChunk
from app.services.file_storage import sanitize_display_filename


def _create_store(client: TestClient, headers: dict[str, str], name: str) -> int:
    resp = client.post("/api/stores", headers=headers, json={"name": name})
    assert resp.status_code == 201
    return resp.json()["id"]


def _build_text_pdf_bytes(text: str) -> bytes:
    """Tao PDF toi gian hop le co lop van ban de kiem thu trich xuat pypdf."""
    escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
    stream = f"BT /F1 12 Tf 72 720 Td ({escaped}) Tj ET".encode("latin-1")
    objects = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        b"3 0 obj\n<< /Type /Page /Parent 2 0 R /Resources << /Font << /F1 4 0 R >> >> /MediaBox [0 0 612 792] /Contents 5 0 R >>\nendobj\n",
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        f"5 0 obj\n<< /Length {len(stream)} >>\nstream\n".encode("latin-1")
        + stream
        + b"\nendstream\nendobj\n",
    ]
    buf = io.BytesIO()
    buf.write(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(buf.tell())
        buf.write(obj)
    xref_pos = buf.tell()
    buf.write(f"xref\n0 {len(offsets)}\n".encode("latin-1"))
    buf.write(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        buf.write(f"{off:010d} 00000 n \n".encode("latin-1"))
    buf.write(
        f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref_pos}\n%%EOF\n".encode("latin-1")
    )
    return buf.getvalue()


def _build_blank_pdf_bytes() -> bytes:
    writer = PdfWriter()
    writer.add_blank_page(width=300, height=300)
    buf = io.BytesIO()
    writer.write(buf)
    return buf.getvalue()


def _build_docx_bytes(paragraphs: list[str]) -> bytes:
    doc = docx.Document()
    for p in paragraphs:
        doc.add_paragraph(p)
    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _build_xlsx_bytes(sheets: dict[str, list[list[object]]]) -> bytes:
    wb = openpyxl.Workbook()
    first = True
    for name, rows in sheets.items():
        ws = wb.active if first else wb.create_sheet(title=name)
        ws.title = name
        first = False
        for row in rows:
            ws.append(row)
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def test_sanitize_display_filename() -> None:
    assert sanitize_display_filename("../../evil/file..name?.txt") == "file.name.txt"
    assert sanitize_display_filename("C:\\Users\\admin\\huong dan.pdf") == "huong dan.pdf"


def test_upload_txt_docx_xlsx_and_text_pdf(
    client: TestClient,
    auth_headers: dict[str, str],
    upload_dir: Path,
    db_session: Session,
) -> None:
    store_id = _create_store(client, auth_headers, "Shop Tài Liệu")

    # 1. TXT
    txt_content = "Hướng dẫn bảo hành sản phẩm.\n" * 40
    txt_resp = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("../huong-dan.txt", txt_content.encode("utf-8"), "text/plain")},
    )
    assert txt_resp.status_code == 202
    txt_doc_id = txt_resp.json()["id"]
    assert txt_resp.json()["file_name"] == "huong-dan.txt"
    assert ".." not in txt_resp.json()["file_name"]

    # Kiem tra ten luu tru tren dia khong trung ten file nguoi dung
    db_doc = db_session.get(Document, txt_doc_id)
    assert db_doc is not None
    assert db_doc.stored_name != "huong-dan.txt"
    assert (upload_dir / db_doc.stored_name).is_file()

    status_resp = client.get(
        f"/api/stores/{store_id}/documents/{txt_doc_id}/status",
        headers=auth_headers,
    )
    assert status_resp.status_code == 200
    assert status_resp.json()["status"] == "COMPLETED"
    assert status_resp.json()["chunk_count"] >= 2

    detail_resp = client.get(
        f"/api/stores/{store_id}/documents/{txt_doc_id}",
        headers=auth_headers,
    )
    assert detail_resp.status_code == 200
    chunks = detail_resp.json()["chunks"]
    assert all(c["store_id"] == store_id and c["normalized_content"] for c in chunks)

    # 2. DOCX
    docx_bytes = _build_docx_bytes(["Chính sách đổi trả hàng trong 7 ngày."])
    docx_resp = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={
            "file": (
                "chinh-sach.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert docx_resp.status_code == 202
    docx_detail = client.get(
        f"/api/stores/{store_id}/documents/{docx_resp.json()['id']}",
        headers=auth_headers,
    ).json()
    assert docx_detail["status"] == "COMPLETED"
    assert "doi tra" in docx_detail["chunks"][0]["normalized_content"]

    # 3. XLSX
    xlsx_bytes = _build_xlsx_bytes(
        {
            "BangGia": [["Sản phẩm", "Giá"], ["Nồi chiên", 1500000]],
            "GhiChu": [["Lưu ý", "Bảo hành 12 tháng"]],
        }
    )
    xlsx_resp = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={
            "file": (
                "bang-gia.xlsx",
                xlsx_bytes,
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            )
        },
    )
    assert xlsx_resp.status_code == 202
    xlsx_detail = client.get(
        f"/api/stores/{store_id}/documents/{xlsx_resp.json()['id']}",
        headers=auth_headers,
    ).json()
    assert xlsx_detail["status"] == "COMPLETED"
    sheet_names = {c["sheet_name"] for c in xlsx_detail["chunks"]}
    assert sheet_names == {"BangGia", "GhiChu"}

    # 4. PDF co lop chu
    pdf_bytes = _build_text_pdf_bytes("Warranty policy valid for 12 months")
    pdf_resp = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("warranty.pdf", pdf_bytes, "application/pdf")},
    )
    assert pdf_resp.status_code == 202
    pdf_detail = client.get(
        f"/api/stores/{store_id}/documents/{pdf_resp.json()['id']}",
        headers=auth_headers,
    ).json()
    assert pdf_detail["status"] == "COMPLETED"
    assert pdf_detail["chunks"][0]["page_number"] == 1
    assert "warranty policy" in pdf_detail["chunks"][0]["normalized_content"]


def test_pdf_without_text_layer_marks_failed(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    store_id = _create_store(client, auth_headers, "Shop Scan")
    blank_pdf = _build_blank_pdf_bytes()

    resp = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("scan.pdf", blank_pdf, "application/pdf")},
    )
    assert resp.status_code == 202
    doc_id = resp.json()["id"]

    status_resp = client.get(
        f"/api/stores/{store_id}/documents/{doc_id}/status",
        headers=auth_headers,
    )
    assert status_resp.status_code == 200
    body = status_resp.json()
    assert body["status"] == "FAILED"
    assert body["chunk_count"] == 0
    assert "không có lớp văn bản" in body["error_message"]


def test_upload_rejects_bad_extension_spoofed_content_and_oversize(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    store_id = _create_store(client, auth_headers, "Shop Bảo Mật")

    # Extension khong duoc phep
    bad_ext = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("script.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400
    assert bad_ext.json()["error"]["code"] == "UNSUPPORTED_FILE_TYPE"

    # Gia mao PDF bang noi dung text thuong
    spoof_pdf = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("fake.pdf", b"not a real pdf", "application/pdf")},
    )
    assert spoof_pdf.status_code == 400
    assert spoof_pdf.json()["error"]["code"] == "INVALID_FILE_CONTENT"

    # Gia mao DOCX bang text thuong
    spoof_docx = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("fake.docx", b"not a zip file", "application/octet-stream")},
    )
    assert spoof_docx.status_code == 400
    assert spoof_docx.json()["error"]["code"] == "INVALID_FILE_CONTENT"

    # Vuot qua gioi han dung luong 10 MB
    limit = get_settings().max_upload_size_bytes
    oversize = client.post(
        f"/api/stores/{store_id}/documents",
        headers=auth_headers,
        files={"file": ("big.txt", b"a" * (limit + 1), "text/plain")},
    )
    assert oversize.status_code == 413
    assert oversize.json()["error"]["code"] == "PAYLOAD_TOO_LARGE"


def test_document_reprocess_delete_and_isolation(
    client: TestClient,
    auth_headers: dict[str, str],
    upload_dir: Path,
    db_session: Session,
) -> None:
    store_a = _create_store(client, auth_headers, "Shop Doc A")
    store_b = _create_store(client, auth_headers, "Shop Doc B")

    upload_resp = client.post(
        f"/api/stores/{store_a}/documents",
        headers=auth_headers,
        files={"file": ("info.txt", "Thông tin cửa hàng A rất rõ ràng.".encode("utf-8"), "text/plain")},
    )
    assert upload_resp.status_code == 202
    doc_id = upload_resp.json()["id"]
    stored_name = db_session.get(Document, doc_id).stored_name

    # Store B khong thay tai lieu cua Store A
    assert client.get(f"/api/stores/{store_b}/documents", headers=auth_headers).json()["total"] == 0
    assert client.get(f"/api/stores/{store_b}/documents/{doc_id}", headers=auth_headers).status_code == 404
    assert client.delete(f"/api/stores/{store_b}/documents/{doc_id}", headers=auth_headers).status_code == 404

    # Reprocess tren Store A thanh cong
    reprocess_resp = client.post(
        f"/api/stores/{store_a}/documents/{doc_id}/reprocess",
        headers=auth_headers,
    )
    assert reprocess_resp.status_code == 202
    status_after = client.get(
        f"/api/stores/{store_a}/documents/{doc_id}/status",
        headers=auth_headers,
    ).json()
    assert status_after["status"] == "COMPLETED"
    assert status_after["chunk_count"] == 1

    # Xoa tai lieu phai xoa ca chunk va file tren dia
    del_resp = client.delete(f"/api/stores/{store_a}/documents/{doc_id}", headers=auth_headers)
    assert del_resp.status_code == 204
    remaining_chunks = db_session.execute(
        select(KnowledgeChunk).where(KnowledgeChunk.document_id == doc_id)
    ).scalars().all()
    assert remaining_chunks == []
    assert not (upload_dir / stored_name).exists()
