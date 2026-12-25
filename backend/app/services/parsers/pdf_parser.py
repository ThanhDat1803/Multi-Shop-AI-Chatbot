from __future__ import annotations

from pathlib import Path

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.services.parsers.base import DocumentParseError, ExtractedSection


def parse_pdf(file_path: Path) -> list[ExtractedSection]:
    try:
        reader = PdfReader(str(file_path))
        if reader.is_encrypted:
            raise DocumentParseError(
                "Tệp PDF đang được bảo vệ bằng mật khẩu, không thể trích xuất nội dung."
            )
    except DocumentParseError:
        raise
    except (PdfReadError, Exception) as exc:
        raise DocumentParseError(
            "Không thể đọc tệp PDF. Tệp có thể bị hỏng hoặc sai định dạng."
        ) from exc

    sections: list[ExtractedSection] = []
    for index, page in enumerate(reader.pages, start=1):
        try:
            text = (page.extract_text() or "").strip()
        except Exception as exc:
            raise DocumentParseError(
                f"Không thể trích xuất văn bản tại trang {index} của tệp PDF."
            ) from exc
        if text:
            sections.append(ExtractedSection(text=text, page_number=index))

    if not sections:
        raise DocumentParseError(
            "Tệp PDF không có lớp văn bản (có thể là bản quét/ảnh). Hệ thống không hỗ trợ OCR."
        )
    return sections
