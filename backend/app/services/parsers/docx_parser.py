from __future__ import annotations

from pathlib import Path

from docx import Document as DocxDocument

from app.services.parsers.base import DocumentParseError, ExtractedSection


def parse_docx(file_path: Path) -> list[ExtractedSection]:
    try:
        doc = DocxDocument(str(file_path))
    except Exception as exc:
        raise DocumentParseError(
            "Không thể đọc tệp DOCX. Tệp có thể bị hỏng hoặc sai định dạng."
        ) from exc

    parts: list[str] = []
    for para in doc.paragraphs:
        text = para.text.strip()
        if text:
            parts.append(text)

    for table in doc.tables:
        for row in table.rows:
            cells = [cell.text.strip().replace("\n", " ") for cell in row.cells]
            line = " | ".join(cell for cell in cells if cell)
            if line:
                parts.append(line)

    combined = "\n".join(parts).strip()
    if not combined:
        raise DocumentParseError("Tệp DOCX không chứa nội dung văn bản.")
    return [ExtractedSection(text=combined)]
