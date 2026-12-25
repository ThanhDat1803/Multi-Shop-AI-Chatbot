from __future__ import annotations

from dataclasses import dataclass


class DocumentParseError(Exception):
    """Loi phan tich noi dung tai lieu co thong bao tieng Viet ro rang."""


@dataclass(frozen=True)
class ExtractedSection:
    text: str
    page_number: int | None = None
    sheet_name: str | None = None
