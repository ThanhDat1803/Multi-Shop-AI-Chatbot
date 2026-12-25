from __future__ import annotations

import re
import unicodedata

_NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
_WHITESPACE_RE = re.compile(r"\s+")

# Cum tu hoi/dem duoc loai bo truoc khi tach tu de khong lam mat tu nghiep vu (vd: 'bao' trong 'bao hanh')
_QUESTION_PHRASES = (
    "cho toi hoi",
    "cho minh hoi",
    "cho em hoi",
    "cho hoi",
    "cho toi biet",
    "cho minh biet",
    "cho em biet",
    "xin hoi",
    "vui long",
    "lam on",
    "cam on",
    "nhu the nao",
    "nhu nao",
    "bao nhieu",
    "bao lau",
    "the nao",
    "khi nao",
    "o dau",
    "co nhung",
    "co cac",
    "co phai",
    "co duoc",
    "co the",
    "cua hang",
    "la gi",
    "may gio",
    "so luong bao nhieu",
)

# Chi giu tu dung thuan chuc nang/dem, tranh loai tu nghiep vu (bao hanh, doi tra, giao hang, gia, ton, kho, con, het...)
VIETNAMESE_STOPWORDS = frozenset(
    {
        "a",
        "ad",
        "admin",
        "ah",
        "ai",
        "anh",
        "ban",
        "biet",
        "boi",
        "cac",
        "can",
        "chi",
        "cho",
        "chu",
        "chua",
        "co",
        "cua",
        "cung",
        "dang",
        "dau",
        "day",
        "de",
        "den",
        "do",
        "duoc",
        "em",
        "gi",
        "giup",
        "hay",
        "hoac",
        "hoi",
        "hon",
        "khong",
        "kia",
        "ko",
        "la",
        "lam",
        "ma",
        "minh",
        "mot",
        "muon",
        "nao",
        "nay",
        "nen",
        "neu",
        "nha",
        "nhat",
        "nhe",
        "nhi",
        "nhu",
        "nhung",
        "nua",
        "o",
        "oi",
        "on",
        "phai",
        "qua",
        "rat",
        "roi",
        "sao",
        "se",
        "shop",
        "tai",
        "the",
        "thi",
        "thu",
        "toi",
        "trong",
        "tu",
        "va",
        "vay",
        "ve",
        "vi",
        "voi",
        "xem",
        "xin",
    }
)

# Tu mo ta y dinh chung, it mang tinh phan biet doi tuong
GENERIC_INTENT_TOKENS = frozenset(
    {
        "san",
        "pham",
        "mat",
        "hang",
        "con",
        "thong",
        "tin",
        "danh",
        "sach",
        "liet",
        "ke",
        "loai",
        "gia",
        "tien",
        "mua",
        "ban",
        "cua",
    }
)

PRODUCT_LIST_PHRASES = (
    "co nhung san pham nao",
    "co cac san pham nao",
    "san pham nao",
    "danh sach san pham",
    "liet ke san pham",
    "tat ca san pham",
    "toan bo san pham",
    "nhung san pham dang ban",
    "co nhung mat hang nao",
    "mat hang nao",
    "ban nhung gi",
    "co ban gi",
    "dang ban gi",
    "co nhung mau nao",
    "nhung loai nao",
    "ban gi",
)


def normalize_text(value: str | None) -> str:
    """Chuan hoa chuoi tieng Viet dung chung: chu thuong, bo dau, khong tra ve None."""
    if not value:
        return ""
    text = value.strip().lower()
    if not text:
        return ""
    # Ky tu d gach ngang tieng Viet khong tach duoc bang NFD
    text = text.replace("đ", "d").replace("Đ", "d")
    decomposed = unicodedata.normalize("NFD", text)
    stripped = "".join(ch for ch in decomposed if unicodedata.category(ch) != "Mn")
    cleaned = _NON_ALNUM_RE.sub(" ", stripped)
    return _WHITESPACE_RE.sub(" ", cleaned).strip()


def _strip_phrases(normalized: str, phrases: tuple[str, ...]) -> str:
    padded = f" {normalized} "
    for phrase in phrases:
        padded = padded.replace(f" {phrase} ", " ")
    return _WHITESPACE_RE.sub(" ", padded).strip()


def tokenize_words(value: str | None) -> list[str]:
    """Tach tu nguyen ven tu van ban da chuan hoa."""
    normalized = normalize_text(value)
    if not normalized:
        return []
    return normalized.split()


def tokenize_keywords(value: str | None) -> list[str]:
    """Tach tu khoa sau khi bo cum tu dem va tu dung tieng Viet, giu thu tu khong trung."""
    normalized = normalize_text(value)
    if not normalized:
        return []
    stripped = _strip_phrases(normalized, _QUESTION_PHRASES)
    seen: set[str] = set()
    keywords: list[str] = []
    for token in stripped.split():
        if token in VIETNAMESE_STOPWORDS:
            continue
        if len(token) < 2 and not token.isdigit():
            continue
        if token not in seen:
            seen.add(token)
            keywords.append(token)
    return keywords


def is_product_listing_query(question: str | None) -> bool:
    """Nhan dien cau hoi dang liet ke san pham cua cua hang."""
    normalized = normalize_text(question)
    if not normalized:
        return False
    padded = f" {normalized} "
    return any(f" {phrase} " in padded for phrase in PRODUCT_LIST_PHRASES)


def format_vnd(amount: int) -> str:
    """Dinh dang gia tien VND co dau cham phan cach hang nghin."""
    return f"{int(amount):,}".replace(",", ".") + "đ"
