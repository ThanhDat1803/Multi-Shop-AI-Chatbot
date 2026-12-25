from __future__ import annotations

from dataclasses import dataclass

from app.core.text import normalize_text
from app.services.parsers.base import ExtractedSection

DEFAULT_CHUNK_SIZE = 800
DEFAULT_CHUNK_OVERLAP = 120


@dataclass(frozen=True)
class ChunkDraft:
    chunk_index: int
    content: str
    normalized_content: str
    page_number: int | None
    sheet_name: str | None


def split_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[str]:
    cleaned = text.strip()
    if not cleaned:
        return []
    if len(cleaned) <= chunk_size:
        return [cleaned]

    chunks: list[str] = []
    start = 0
    total_len = len(cleaned)

    while start < total_len:
        end = min(start + chunk_size, total_len)
        if end < total_len:
            # Uu tien cat o ranh gioi doan, cau hoac khoang trang
            split_pos = max(
                cleaned.rfind("\n\n", start + chunk_size // 2, end),
                cleaned.rfind("\n", start + chunk_size // 2, end),
                cleaned.rfind(". ", start + chunk_size // 2, end),
                cleaned.rfind(" ", start + chunk_size // 2, end),
            )
            if split_pos > start:
                end = split_pos + (1 if cleaned[split_pos] in {".", "\n"} else 0)

        piece = cleaned[start:end].strip()
        if piece:
            chunks.append(piece)
        if end >= total_len:
            break
        start = max(start + 1, end - chunk_overlap)

    return chunks


def build_chunks_from_sections(
    sections: list[ExtractedSection],
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
) -> list[ChunkDraft]:
    drafts: list[ChunkDraft] = []
    chunk_index = 0
    for section in sections:
        for piece in split_text(
            section.text,
            chunk_size=chunk_size,
            chunk_overlap=chunk_overlap,
        ):
            normalized = normalize_text(piece)
            if not normalized:
                continue
            drafts.append(
                ChunkDraft(
                    chunk_index=chunk_index,
                    content=piece,
                    normalized_content=normalized,
                    page_number=section.page_number,
                    sheet_name=section.sheet_name,
                )
            )
            chunk_index += 1
    return drafts
