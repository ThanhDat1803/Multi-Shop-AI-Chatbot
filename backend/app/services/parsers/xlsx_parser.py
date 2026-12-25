from __future__ import annotations

from pathlib import Path

from openpyxl import load_workbook

from app.services.parsers.base import DocumentParseError, ExtractedSection


def parse_xlsx(file_path: Path) -> list[ExtractedSection]:
    wb = None
    try:
        wb = load_workbook(filename=str(file_path), read_only=True, data_only=True)
        sections: list[ExtractedSection] = []
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            rows_text: list[str] = []
            for row in sheet.iter_rows(values_only=True):
                values = [
                    str(cell).strip()
                    for cell in row
                    if cell is not None and str(cell).strip() != ""
                ]
                if values:
                    rows_text.append(" | ".join(values))
            if rows_text:
                sections.append(
                    ExtractedSection(
                        text="\n".join(rows_text),
                        sheet_name=sheet_name,
                    )
                )
    except Exception as exc:
        raise DocumentParseError(
            "Không thể đọc tệp XLSX. Tệp có thể bị hỏng hoặc sai định dạng."
        ) from exc
    finally:
        if wb is not None:
            wb.close()

    if not sections:
        raise DocumentParseError("Tệp XLSX không chứa dữ liệu văn bản.")
    return sections
