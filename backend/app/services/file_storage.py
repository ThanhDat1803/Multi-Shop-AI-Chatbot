from __future__ import annotations

import io
import re
import uuid
import zipfile
from pathlib import Path

from app.core.config import get_settings
from app.core.constants import ALLOWED_UPLOAD_EXTENSIONS
from app.core.errors import AppError

# Loai bo ky tu cam tren Windows/Linux va ky tu dieu khien
_FORBIDDEN_CHARS_RE = re.compile(r'[<>:"/\\|?*\x00-\x1f]+')
_DOTS_SPACES_RE = re.compile(r"\.{2,}")
_MULTISPACE_RE = re.compile(r"\s+")

_PDF_MAGIC = b"%PDF-"


def sanitize_display_filename(raw_name: str | None) -> str:
    """Lam sach ten file nguoi dung chi de hien thi: bo duong dan, '..', ky tu cam."""
    if not raw_name:
        raise AppError(
            code="INVALID_FILENAME",
            message="Tên tệp không được để trống.",
            status_code=400,
        )
    # Cat bo moi phan thu muc tren Windows va POSIX
    base = raw_name.replace("\\", "/").split("/")[-1].strip()
    base = _DOTS_SPACES_RE.sub(".", base)
    base = _FORBIDDEN_CHARS_RE.sub("", base)
    base = _MULTISPACE_RE.sub(" ", base).strip(" .")

    if not base or base in {".", ".."}:
        raise AppError(
            code="INVALID_FILENAME",
            message="Tên tệp không hợp lệ.",
            status_code=400,
        )

    suffix = Path(base).suffix.lower()
    stem = Path(base).stem.strip(" .")
    if not stem:
        raise AppError(
            code="INVALID_FILENAME",
            message="Tên tệp không hợp lệ.",
            status_code=400,
        )
    # Gioi han do dai de khong vuot cot DB (255)
    max_stem = 200
    if len(stem) > max_stem:
        stem = stem[:max_stem].rstrip(" .")
    return f"{stem}{suffix}"


def validate_extension(display_filename: str) -> str:
    ext = Path(display_filename).suffix.lower()
    if ext not in ALLOWED_UPLOAD_EXTENSIONS:
        allowed = ", ".join(sorted(ALLOWED_UPLOAD_EXTENSIONS))
        raise AppError(
            code="UNSUPPORTED_FILE_TYPE",
            message=f"Định dạng tệp không được hỗ trợ. Chỉ chấp nhận: {allowed}.",
            status_code=400,
        )
    return ext


def validate_file_content(ext: str, data: bytes) -> None:
    """Kiem tra noi dung thuc cua file de ngan gia mao phan mo rong."""
    if not data:
        raise AppError(
            code="EMPTY_FILE",
            message="Tệp tải lên đang rỗng.",
            status_code=400,
        )

    if ext == ".pdf":
        # PDF hop le bat dau bang %PDF- (cho phep vai byte whitespace o dau file)
        if _PDF_MAGIC not in data[:16]:
            raise AppError(
                code="INVALID_FILE_CONTENT",
                message="Nội dung tệp không phải là định dạng PDF hợp lệ.",
                status_code=400,
            )
        return

    if ext == ".docx":
        if not _is_valid_zip_with_entries(data, {"[Content_Types].xml", "word/document.xml"}):
            raise AppError(
                code="INVALID_FILE_CONTENT",
                message="Nội dung tệp không phải là định dạng DOCX hợp lệ.",
                status_code=400,
            )
        return

    if ext == ".xlsx":
        if not _is_valid_zip_with_entries(data, {"[Content_Types].xml", "xl/workbook.xml"}):
            raise AppError(
                code="INVALID_FILE_CONTENT",
                message="Nội dung tệp không phải là định dạng XLSX hợp lệ.",
                status_code=400,
            )
        return

    if ext == ".txt":
        if b"\x00" in data:
            raise AppError(
                code="INVALID_FILE_CONTENT",
                message="Nội dung tệp TXT không hợp lệ (chứa dữ liệu nhị phân).",
                status_code=400,
            )
        try:
            data.decode("utf-8-sig")
        except UnicodeDecodeError as exc:
            raise AppError(
                code="INVALID_FILE_CONTENT",
                message="Tệp TXT phải được mã hóa theo chuẩn UTF-8.",
                status_code=400,
            ) from exc
        return


def _is_valid_zip_with_entries(data: bytes, required_entries: set[str]) -> bool:
    if len(data) < 4 or data[:2] != b"PK":
        return False
    try:
        with zipfile.ZipFile(io.BytesIO(data), "r") as zf:
            names = set(zf.namelist())
            return required_entries.issubset(names)
    except (zipfile.BadZipFile, OSError):
        return False


def get_upload_root(upload_dir: Path | None = None) -> Path:
    root = (upload_dir or get_settings().resolved_upload_dir).resolve()
    root.mkdir(parents=True, exist_ok=True)
    return root


def generate_stored_name(ext: str) -> str:
    return f"{uuid.uuid4().hex}{ext}"


def resolve_stored_path(stored_name: str, upload_dir: Path | None = None) -> Path:
    root = get_upload_root(upload_dir)
    # Chan path traversal bang ten luu tru
    safe_name = Path(stored_name).name
    if safe_name != stored_name:
        raise AppError(
            code="INVALID_STORAGE_PATH",
            message="Đường dẫn tệp lưu trữ không hợp lệ.",
            status_code=400,
        )
    target = (root / safe_name).resolve()
    if target.parent != root:
        raise AppError(
            code="INVALID_STORAGE_PATH",
            message="Đường dẫn tệp lưu trữ không hợp lệ.",
            status_code=400,
        )
    return target


def save_uploaded_bytes(stored_name: str, data: bytes, upload_dir: Path | None = None) -> Path:
    target = resolve_stored_path(stored_name, upload_dir)
    target.write_bytes(data)
    return target


def delete_stored_file(stored_name: str, upload_dir: Path | None = None) -> None:
    try:
        target = resolve_stored_path(stored_name, upload_dir)
    except AppError:
        return
    try:
        target.unlink()
    except FileNotFoundError:
        return
