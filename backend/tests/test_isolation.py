from __future__ import annotations

import json
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps import get_gemini_http_client
from app.core.config import get_settings
from app.core.constants import NO_DATA_RESPONSE_MESSAGE
from app.models import FAQ, KnowledgeChunk, Policy, Product
from app.scripts.seed_demo import seed_demo_data


def test_seed_demo_is_idempotent_and_populates_normalized_fields(
    db_session: Session,
    upload_dir: Path,
) -> None:
    first = seed_demo_data(db_session, upload_dir=upload_dir)
    second = seed_demo_data(db_session, upload_dir=upload_dir)

    assert first["created_stores"] == 2
    assert second["created_stores"] == 0
    assert first["techzone_store_id"] == second["techzone_store_id"]
    assert first["moc_spa_store_id"] == second["moc_spa_store_id"]

    for faq in db_session.execute(select(FAQ)).scalars().all():
        assert faq.normalized_question
        assert faq.normalized_answer
    for prod in db_session.execute(select(Product)).scalars().all():
        assert prod.normalized_name
        assert prod.normalized_sku is not None
        assert prod.normalized_description is not None
    for pol in db_session.execute(select(Policy)).scalars().all():
        assert pol.normalized_title
        assert pol.normalized_content
    for chunk in db_session.execute(select(KnowledgeChunk)).scalars().all():
        assert chunk.normalized_content


def test_cross_store_isolation_across_knowledge_and_chat(
    client: TestClient,
    auth_headers: dict[str, str],
    db_session: Session,
    upload_dir: Path,
) -> None:
    ids = seed_demo_data(db_session, upload_dir=upload_dir)
    tech_id = ids["techzone_store_id"]
    spa_id = ids["moc_spa_store_id"]

    gemini_calls = {"count": 0}

    def fail_if_called(_request: httpx.Request) -> httpx.Response:
        gemini_calls["count"] += 1
        return httpx.Response(500)

    mock_http = httpx.Client(transport=httpx.MockTransport(fail_if_called))
    client.app.dependency_overrides[get_gemini_http_client] = lambda: mock_http

    try:
        # 1. Hoi san pham cua cua hang B tren cua hang A -> NO_DATA, khong goi Gemini
        cross_q1 = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": tech_id, "message": "Serum Vitamin C giá bao nhiêu?"},
        )
        assert cross_q1.status_code == 200
        body1 = cross_q1.json()
        assert body1["response_status"] == "NO_DATA"
        assert body1["answer"] == NO_DATA_RESPONSE_MESSAGE
        assert body1["used_gemini"] is False
        assert body1["sources"] == []

        # 2. Hoi san pham cua cua hang A tren cua hang B -> NO_DATA, khong goi Gemini
        cross_q2 = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": spa_id, "message": "iPhone 15 Pro Max còn hàng không?"},
        )
        assert cross_q2.status_code == 200
        body2 = cross_q2.json()
        assert body2["response_status"] == "NO_DATA"
        assert body2["answer"] == NO_DATA_RESPONSE_MESSAGE
        assert body2["used_gemini"] is False
        assert body2["sources"] == []

        # 3. Cau hoi khong co du lieu o ca hai cua hang
        no_data = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": tech_id, "message": "Cửa hàng có bán xe máy điện không?"},
        )
        assert no_data.status_code == 200
        assert no_data.json()["response_status"] == "NO_DATA"
        assert no_data.json()["answer"] == NO_DATA_RESPONSE_MESSAGE

        # 4. Cau hoi liet ke chi tra san pham ACTIVE cua dung cua hang
        list_tech = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": tech_id, "message": "Có những sản phẩm nào?"},
        ).json()
        assert list_tech["response_status"] == "SUCCESS"
        assert list_tech["used_gemini"] is False
        assert "iPhone 15 Pro Max" in list_tech["answer"]
        assert "iPhone 12 Cũ" not in list_tech["answer"]
        assert "Serum Vitamin C" not in list_tech["answer"]
        assert len(list_tech["sources"]) == 4

        list_spa = client.post(
            "/api/chat",
            headers=auth_headers,
            json={"store_id": spa_id, "message": "Shop đang bán gì?"},
        ).json()
        assert list_spa["response_status"] == "SUCCESS"
        assert list_spa["used_gemini"] is False
        assert "Serum Vitamin C" in list_spa["answer"]
        assert "iPhone 15 Pro Max" not in list_spa["answer"]
        assert len(list_spa["sources"]) == 4

        assert gemini_calls["count"] == 0

        # 5. Khong cho phep tiep tuc hoi thoai cua cua hang A bang store_id cua cua hang B
        hijack = client.post(
            "/api/chat",
            headers=auth_headers,
            json={
                "store_id": spa_id,
                "conversation_id": list_tech["conversation_id"],
                "message": "Cho tôi hỏi thêm",
            },
        )
        assert hijack.status_code == 404
    finally:
        mock_http.close()


def test_two_source_mixed_queries_stay_isolated_per_store(
    client: TestClient,
    auth_headers: dict[str, str],
    db_session: Session,
    upload_dir: Path,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-fake-key-isolation")
    get_settings.cache_clear()

    ids = seed_demo_data(db_session, upload_dir=upload_dir)
    tech_id = ids["techzone_store_id"]
    spa_id = ids["moc_spa_store_id"]

    prompts: list[str] = []

    def handler(request: httpx.Request) -> httpx.Response:
        body = json.loads(request.content.decode("utf-8"))
        prompt = body["contents"][0]["parts"][0]["text"]
        prompts.append(prompt)
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "answer": "Đã trả lời dựa trên 2 nguồn của đúng cửa hàng.",
                                            "used_source_ids": ["P1", "PL1"],
                                        },
                                        ensure_ascii=False,
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    mock_http = httpx.Client(transport=httpx.MockTransport(handler))
    client.app.dependency_overrides[get_gemini_http_client] = lambda: mock_http

    try:
        tech_resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={
                "store_id": tech_id,
                "message": "iPhone 15 Pro Max giá bao nhiêu và chính sách bảo hành thế nào?",
            },
        )
        assert tech_resp.status_code == 200
        tech_body = tech_resp.json()
        assert tech_body["used_gemini"] is True
        assert {s["source_type"] for s in tech_body["sources"]} == {"PRODUCT", "POLICY"}
        assert "29.990.000đ" in prompts[0]
        assert "Mộc Spa" not in prompts[0]
        assert "Serum Vitamin C" not in prompts[0]

        spa_resp = client.post(
            "/api/chat",
            headers=auth_headers,
            json={
                "store_id": spa_id,
                "message": "Kem chống nắng SPF50+ và chính sách đổi trả mỹ phẩm?",
            },
        )
        assert spa_resp.status_code == 200
        spa_body = spa_resp.json()
        assert spa_body["used_gemini"] is True
        assert {s["source_type"] for s in spa_body["sources"]} == {"PRODUCT", "POLICY"}
        assert "350.000đ" in prompts[1]
        assert "TechZone" not in prompts[1]
        assert "iPhone 15 Pro Max" not in prompts[1]
    finally:
        mock_http.close()
        get_settings.cache_clear()
