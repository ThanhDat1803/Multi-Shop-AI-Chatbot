from __future__ import annotations

from pathlib import Path

from app.services.parsers.base import DocumentParseError, ExtractedSection
from app.services.parsers.docx_parser import parse_docx
from app.services.parsers.pdf_parser import parse_pdf
from app.services.parsers.txt_parser import parse_txt
from app.services.parsers.xlsx_parser import parse_xlsx

_PARSERS = {
    "pdf": parse_pdf,
    "docx": parse_docx,
    "txt": parse_txt,
    "xlsx": parse_xlsx,
}


def parse_document(file_path: Path, file_type: str) -> list[ExtractedSection]:
    parser = _PARSERS.get(file_type.lower().lstrip("."))
    if parser is None:
        raise DocumentParseError(f"Định dạng tài liệu '{file_type}' chưa được hỗ trợ.")
    return parser(file_path)


__all__ = ["DocumentParseError", "ExtractedSection", "parse_document"]
