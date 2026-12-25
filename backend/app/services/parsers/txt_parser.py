from __future__ import annotations

from pathlib import Path

from app.services.parsers.base import DocumentParseError, ExtractedSection


def parse_txt(file_path: Path) -> list[ExtractedSection]:
    try:
        raw = file_path.read_bytes()
    except OSError as exc:
        raise DocumentParseError("Không thể đọc tệp TXT từ ổ đĩa.") from exc

    if b"\x00" in raw:
        raise DocumentParseError("Tệp TXT chứa dữ liệu nhị phân không hợp lệ.")
    try:
        text = raw.decode("utf-8-sig").strip()
    except UnicodeDecodeError as exc:
        raise DocumentParseError("Tệp TXT phải được mã hóa UTF-8.") from exc

    if not text:
        raise DocumentParseError("Tệp TXT không chứa nội dung văn bản.")
    return [ExtractedSection(text=text)]
