from __future__ import annotations

import json

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.api.deps import get_gemini_http_client
from app.core.config import get_settings
from app.core.constants import NO_DATA_RESPONSE_MESSAGE
from app.models import Message, MessageSource


def _create_store(client: TestClient, headers: dict[str, str], name: str) -> int:
    resp = client.post("/api/stores", headers=headers, json={"name": name})
    assert resp.status_code == 201
    return resp.json()["id"]


def _seed_phone_shop(client: TestClient, headers: dict[str, str], store_id: int) -> tuple[int, int, int]:
    prod_resp = client.post(
        f"/api/stores/{store_id}/products",
        headers=headers,
        json={
            "name": "iPhone 15 Pro Max",
            "sku": "IP15PM256",
            "brand": "Apple",
            "model": "15 Pro Max",
            "variant": "256GB Titan",
            "category": "Điện thoại",
            "description": "Màn hình OLED 6.7 inch, chip A17 Pro.",
            "price": 29990000,
            "stock_quantity": 5,
        },
    )
    assert prod_resp.status_code == 201

    policy_resp = client.post(
        f"/api/stores/{store_id}/policies",
        headers=headers,
        json={
            "title": "Chính sách bảo hành điện thoại",
            "content": "Bảo hành chính hãng 12 tháng, đổi mới 1-1 trong 30 ngày đầu nếu lỗi nhà sản xuất.",
        },
    )
    assert policy_resp.status_code == 201

    faq_resp = client.post(
        f"/api/stores/{store_id}/faqs",
        headers=headers,
        json={
            "question": "Cửa hàng có giao hàng hỏa tốc không?",
            "answer": "Có, giao nội thành trong 2 giờ với phí 30.000đ.",
        },
    )
    assert faq_resp.status_code == 201
    return prod_resp.json()["id"], policy_resp.json()["id"], faq_resp.json()["id"]


def test_chat_no_data_does_not_call_gemini(
    client: TestClient,
    auth_headers: dict[str, str],
    db_session: Session,
) -> None:
    store_id = _create_store(client, auth_headers, "Shop Điện Thoại")
    _seed_phone_shop(client, auth_headers, store_id)

    called = {"count": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        called["count"] += 1
        return httpx.Response(500)

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.dependency_overrides[get_gemini_http_client] = lambda: mock_http

    try:
        resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": store_id, "message": "Thời tiết hôm nay ở Hà Nội ra sao?"},
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["answer"] == NO_DATA_RESPONSE_MESSAGE
        assert body["response_status"] == "NO_DATA"
        assert body["used_gemini"] is False
        assert body["sources"] == []
        assert called["count"] == 0

        source_count = db_session.execute(select(func.count(MessageSource.id))).scalar_one()
        assert source_count == 0
    finally:
        mock_http.close()


def test_chat_product_listing_and_product_only_skip_gemini(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    store_id = _create_store(client, auth_headers, "Shop Apple")
    prod_id, _, _ = _seed_phone_shop(client, auth_headers, store_id)

    called = {"count": 0}

    def handler(_request: httpx.Request) -> httpx.Response:
        called["count"] += 1
        return httpx.Response(500)

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.dependency_overrides[get_gemini_http_client] = lambda: mock_http

    try:
        # 1. Cau hoi liet ke san pham
        list_resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": store_id, "message": "Cửa hàng có những sản phẩm nào?"},
        )
        assert list_resp.status_code == 200
        list_body = list_resp.json()
        assert list_body["response_status"] == "SUCCESS"
        assert list_body["used_gemini"] is False
        assert "iPhone 15 Pro Max" in list_body["answer"]
        assert "29.990.000đ" in list_body["answer"]
        assert "Còn 5 sản phẩm" in list_body["answer"]
        assert len(list_body["sources"]) == 1
        assert list_body["sources"][0]["source_type"] == "PRODUCT"
        assert list_body["sources"][0]["source_id"] == prod_id

        # 2. Cau hoi chi ve mot san pham cu the
        prod_resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={
                "store_id": store_id,
                "conversation_id": list_body["conversation_id"],
                "message": "iPhone 15 Pro Max giá bao nhiêu?",
            },
        )
        assert prod_resp.status_code == 200
        prod_body = prod_resp.json()
        assert prod_body["conversation_id"] == list_body["conversation_id"]
        assert prod_body["used_gemini"] is False
        assert "29.990.000đ" in prod_body["answer"]
        assert "IP15PM256" in prod_body["answer"]
        assert called["count"] == 0
    finally:
        mock_http.close()


def test_chat_mixed_two_sources_calls_gemini_and_saves_only_used_sources(
    client: TestClient,
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-123456")
    get_settings.cache_clear()

    store_id = _create_store(client, auth_headers, "Shop Hai Nguồn")
    prod_id, policy_id, _ = _seed_phone_shop(client, auth_headers, store_id)

    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["url"] = str(request.url)
        captured["api_key_header"] = request.headers.get("x-goog-api-key")
        body = json.loads(request.content.decode("utf-8"))
        captured["prompt_text"] = body["contents"][0]["parts"][0]["text"]
        gemini_json = {
            "answer": "iPhone 15 Pro Max có giá 29.990.000đ (còn 5 sản phẩm) và được bảo hành chính hãng 12 tháng, đổi mới 1-1 trong 30 ngày đầu.",
            "used_source_ids": ["P1", "PL1"],
        }
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": json.dumps(gemini_json, ensure_ascii=False)}]}}
                ]
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.dependency_overrides[get_gemini_http_client] = lambda: mock_http

    try:
        resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={
                "store_id": store_id,
                "message": "iPhone 15 Pro Max giá và chính sách bảo hành thế nào?",
            },
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["used_gemini"] is True
        assert data["response_status"] == "SUCCESS"
        assert "29.990.000đ" in data["answer"]
        assert "12 tháng" in data["answer"]

        # Khong truyen API key tren URL, ma qua header
        assert "test-fake-key-123456" not in str(captured["url"])
        assert captured["api_key_header"] == "test-fake-key-123456"
        assert "gemini-3.5-flash-lite" in str(captured["url"])
        assert "29.990.000đ" in str(captured["prompt_text"])
        assert "12 tháng" in str(captured["prompt_text"])

        saved_sources = {(s["source_type"], s["source_id"]) for s in data["sources"]}
        assert saved_sources == {("PRODUCT", prod_id), ("POLICY", policy_id)}

        # Kiem tra lich su hoi thoai tra ve kem nguon
        conv_detail = client.get(
            f"/api/stores/{store_id}/conversations/{data['conversation_id']}",
            headers=auth_headers,
        )
        assert conv_detail.status_code == 200
        msgs = conv_detail.json()["messages"]
        assert len(msgs) == 2
        assert msgs[0]["role"] == "USER"
        assert msgs[1]["role"] == "ASSISTANT"
        assert len(msgs[1]["sources"]) == 2
    finally:
        mock_http.close()
        get_settings.cache_clear()


@pytest.mark.parametrize(
    ("exc_or_status", "expected_http", "expected_code"),
    [
        (httpx.TimeoutException("timeout"), 504, "AI_TIMEOUT"),
        (429, 429, "AI_QUOTA_EXCEEDED"),
        (500, 502, "AI_SERVICE_ERROR"),
    ],
)
def test_chat_gemini_errors_do_not_save_fake_answer(
    client: TestClient,
    auth_headers: dict[str, str],
    db_session: Session,
    monkeypatch: pytest.MonkeyPatch,
    exc_or_status: Exception | int,
    expected_http: int,
    expected_code: str,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-123456")
    get_settings.cache_clear()

    store_id = _create_store(client, auth_headers, "Shop Lỗi AI")
    _seed_phone_shop(client, auth_headers, store_id)

    def handler(_request: httpx.Request) -> httpx.Response:
        if isinstance(exc_or_status, Exception):
            raise exc_or_status
        return httpx.Response(exc_or_status, json={"error": {"message": "upstream failure"}})

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.dependency_overrides[get_gemini_http_client] = lambda: mock_http

    try:
        resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": store_id, "message": "Chính sách bảo hành là gì?"},
        )
        assert resp.status_code == expected_http
        assert resp.json()["error"]["code"] == expected_code

        # Khong luu cau tra loi gia khi Gemini loi
        msg_count = db_session.execute(select(func.count(Message.id))).scalar_one()
        assert msg_count == 0
    finally:
        mock_http.close()
        get_settings.cache_clear()


def test_conversation_isolation_and_dashboard_summary(
    client: TestClient,
    auth_headers: dict[str, str],
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "secret-never-return-this")
    get_settings.cache_clear()
    try:
        store_a = _create_store(client, auth_headers, "Shop A")
        store_b = _create_store(client, auth_headers, "Shop B")
        _seed_phone_shop(client, auth_headers, store_a)

        chat_resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": store_a, "message": "Có những sản phẩm nào?"},
        )
        assert chat_resp.status_code == 200
        conv_id = chat_resp.json()["conversation_id"]

        # Store B khong the xem, tiep tuc hoac xoa hoi thoai cua Store A
        assert client.get(f"/api/stores/{store_b}/conversations", headers=auth_headers).json()["total"] == 0
        assert client.get(
            f"/api/stores/{store_b}/conversations/{conv_id}",
            headers=auth_headers,
        ).status_code == 404
        assert client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": store_b, "conversation_id": conv_id, "message": "Xin chào"},
        ).status_code == 404
        assert client.delete(
            f"/api/stores/{store_b}/conversations/{conv_id}",
            headers=auth_headers,
        ).status_code == 404

        # Dashboard summary khong lo API key
        dash = client.get("/api/dashboard/summary", headers=auth_headers)
        assert dash.status_code == 200
        dash_text = dash.text
        assert "secret-never-return-this" not in dash_text
        dash_json = dash.json()
        assert dash_json["total_stores"] == 2
        assert dash_json["total_conversations"] == 1
        assert dash_json["total_messages"] == 2
        assert dash_json["system_status"]["gemini_configured"] is True
        assert dash_json["system_status"]["gemini_model"] == "gemini-3.5-flash-lite"
        assert len(dash_json["seven_day_activity"]) == 7

        # Loc theo store_id
        dash_b = client.get(f"/api/dashboard/summary?store_id={store_b}", headers=auth_headers).json()
        assert dash_b["total_products"] == 0
        assert dash_b["total_conversations"] == 0
    finally:
        get_settings.cache_clear()
