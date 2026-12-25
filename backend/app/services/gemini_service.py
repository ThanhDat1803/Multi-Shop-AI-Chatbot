from __future__ import annotations

import json
import logging
import re
from dataclasses import dataclass

import httpx

from app.core.config import get_settings
from app.core.constants import NO_DATA_RESPONSE_MESSAGE
from app.core.errors import AppError
from app.services.retrieval_service import RetrievedItem

logger = logging.getLogger(__name__)

_CODE_FENCE_RE = re.compile(r"^```(?:json)?\s*|\s*```$", re.IGNORECASE | re.DOTALL)

_SYSTEM_INSTRUCTION = f"""Bạn là trợ lý chăm sóc khách hàng của cửa hàng.
Quy tắc bắt buộc:
1. Chỉ sử dụng DUY NHẤT thông tin trong danh sách NGUỒN được cung cấp.
2. Tuyệt đối KHÔNG tự bịa đặt giá bán, tồn kho, thời gian bảo hành, thông số kỹ thuật, chính sách hay thông tin ngoài nguồn.
3. Giữ nguyên chính xác mọi con số, giá tiền (VND), số lượng tồn kho và điều kiện từ nguồn.
4. Trả lời ngắn gọn, lịch sự, tự nhiên bằng tiếng Việt.
5. Nếu các nguồn được cung cấp không đủ để trả lời câu hỏi, đặt answer chính xác là: "{NO_DATA_RESPONSE_MESSAGE}" và used_source_ids là [].
6. Trả về đúng định dạng JSON:
{{"answer": "câu trả lời tiếng Việt", "used_source_ids": ["ID nguồn thực sự đã dùng"]}}
Chỉ liệt kê các ID nguồn thực sự xuất hiện trong phần NGUỒN và được dùng để tạo câu trả lời."""


@dataclass(frozen=True)
class GeminiAnswer:
    answer: str
    used_source_ids: list[str]
    is_no_data: bool


def _build_sources_prompt(
    store_name: str,
    question: str,
    labeled_items: list[tuple[str, RetrievedItem]],
) -> str:
    blocks = []
    for ref_id, item in labeled_items:
        blocks.append(f"[{ref_id}] ({item.source_type.value}) {item.title}\n{item.content}")
    sources_text = "\n\n---\n\n".join(blocks)
    return (
        f"Cửa hàng: {store_name}\n\n"
        f"NGUỒN DỮ LIỆU:\n{sources_text}\n\n"
        f"CÂU HỎI CỦA KHÁCH HÀNG:\n{question}"
    )


def _parse_gemini_json(
    raw_text: str,
    valid_ref_ids: set[str],
) -> GeminiAnswer:
    cleaned = _CODE_FENCE_RE.sub("", raw_text.strip()).strip()
    try:
        parsed = json.loads(cleaned)
    except json.JSONDecodeError:
        text = raw_text.strip()
        if not text or text == NO_DATA_RESPONSE_MESSAGE:
            return GeminiAnswer(
                answer=NO_DATA_RESPONSE_MESSAGE,
                used_source_ids=[],
                is_no_data=True,
            )
        return GeminiAnswer(
            answer=text,
            used_source_ids=sorted(valid_ref_ids),
            is_no_data=False,
        )

    if not isinstance(parsed, dict):
        return GeminiAnswer(
            answer=NO_DATA_RESPONSE_MESSAGE,
            used_source_ids=[],
            is_no_data=True,
        )

    answer = str(parsed.get("answer") or "").strip()
    raw_ids = parsed.get("used_source_ids")
    used_ids: list[str] = []
    if isinstance(raw_ids, list):
        seen: set[str] = set()
        for entry in raw_ids:
            ref_id = str(entry).strip()
            if ref_id in valid_ref_ids and ref_id not in seen:
                seen.add(ref_id)
                used_ids.append(ref_id)

    if not answer or answer == NO_DATA_RESPONSE_MESSAGE:
        return GeminiAnswer(
            answer=NO_DATA_RESPONSE_MESSAGE,
            used_source_ids=[],
            is_no_data=True,
        )
    return GeminiAnswer(
        answer=answer,
        used_source_ids=used_ids,
        is_no_data=False,
    )


def generate_grounded_answer(
    *,
    store_name: str,
    question: str,
    labeled_items: list[tuple[str, RetrievedItem]],
    http_client: httpx.Client | None = None,
) -> GeminiAnswer:
    """Goi Gemini REST API qua httpx de dien dat cau tra loi chi dua tren nguon DB."""
    settings = get_settings()
    if not settings.gemini_api_key.strip():
        logger.warning("Gemini API key is not configured.")
        raise AppError(
            code="AI_NOT_CONFIGURED",
            message="Chưa cấu hình khóa API Gemini. Vui lòng thiết lập GEMINI_API_KEY trong tệp .env.",
            status_code=503,
        )

    url = (
        f"{settings.resolved_gemini_base_url}/models/"
        f"{settings.gemini_model}:generateContent"
    )
    payload = {
        "systemInstruction": {
            "parts": [{"text": _SYSTEM_INSTRUCTION}],
        },
        "contents": [
            {
                "role": "user",
                "parts": [
                    {
                        "text": _build_sources_prompt(
                            store_name=store_name,
                            question=question,
                            labeled_items=labeled_items,
                        )
                    }
                ],
            }
        ],
        "generationConfig": {
            "temperature": 0.2,
            "responseMimeType": "application/json",
        },
    }
    headers = {
        "Content-Type": "application/json",
        # Gui khoa qua header de khong bao gio lo tren URL hoac log
        "x-goog-api-key": settings.gemini_api_key,
    }

    try:
        if http_client is not None:
            response = http_client.post(
                url,
                headers=headers,
                json=payload,
                timeout=settings.gemini_timeout_seconds,
            )
        else:
            with httpx.Client(timeout=settings.gemini_timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
    except httpx.TimeoutException as exc:
        logger.warning("Gemini request timed out after %.1fs", settings.gemini_timeout_seconds)
        raise AppError(
            code="AI_TIMEOUT",
            message="Hệ thống AI đang phản hồi quá thời gian. Vui lòng thử lại sau.",
            status_code=504,
        ) from exc
    except httpx.RequestError as exc:
        logger.warning("Gemini network error: %s", type(exc).__name__)
        raise AppError(
            code="AI_SERVICE_ERROR",
            message="Không thể kết nối đến dịch vụ AI lúc này. Vui lòng thử lại sau.",
            status_code=502,
        ) from exc

    if response.status_code == 429:
        logger.warning("Gemini quota/rate limit exceeded (HTTP 429).")
        raise AppError(
            code="AI_QUOTA_EXCEEDED",
            message="Hệ thống AI tạm thời hết hạn mức hoặc quá tải. Vui lòng thử lại sau ít phút.",
            status_code=429,
        )
    if response.status_code in {401, 403}:
        logger.error("Gemini authentication/authorization failed (HTTP %s).", response.status_code)
        raise AppError(
            code="AI_AUTH_ERROR",
            message="Khóa API Gemini không hợp lệ hoặc không có quyền truy cập.",
            status_code=503,
        )
    if response.status_code >= 400:
        logger.error("Gemini returned HTTP error status=%s.", response.status_code)
        raise AppError(
            code="AI_SERVICE_ERROR",
            message="Dịch vụ AI đang gặp sự cố. Vui lòng thử lại sau.",
            status_code=502,
        )

    try:
        data = response.json()
        candidates = data.get("candidates") or []
        parts = candidates[0]["content"]["parts"]
        raw_text = "".join(str(part.get("text", "")) for part in parts).strip()
    except (ValueError, KeyError, IndexError, TypeError) as exc:
        logger.warning("Gemini returned malformed or empty response payload.")
        raise AppError(
            code="AI_SERVICE_ERROR",
            message="Phản hồi từ dịch vụ AI không hợp lệ. Vui lòng thử lại sau.",
            status_code=502,
        ) from exc

    if not raw_text:
        logger.warning("Gemini returned empty text candidate.")
        raise AppError(
            code="AI_SERVICE_ERROR",
            message="Dịch vụ AI không trả về nội dung phù hợp. Vui lòng thử lại sau.",
            status_code=502,
        )

    valid_ref_ids = {ref_id for ref_id, _ in labeled_items}
    return _parse_gemini_json(raw_text, valid_ref_ids)
