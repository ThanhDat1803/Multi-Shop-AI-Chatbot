from __future__ import annotations

from fastapi.testclient import TestClient


def test_stores_require_auth(client: TestClient) -> None:
    assert client.get("/api/stores").status_code == 401
    assert client.post("/api/stores", json={"name": "A"}).status_code == 401


def test_store_crud_and_soft_delete(client: TestClient, auth_headers: dict[str, str]) -> None:
    create_resp = client.post(
        "/api/stores",
        headers=auth_headers,
        json={
            "name": "Cửa hàng Điện máy Xanh Mini",
            "description": "Chuyên bán thiết bị gia dụng",
            "address": "123 Lê Lợi, Quận 1",
            "opening_hours": "08:00 - 21:00",
            "phone": "0901234567",
            "status": "ACTIVE",
        },
    )
    assert create_resp.status_code == 201
    store = create_resp.json()
    store_id = store["id"]
    assert store["deleted_at"] is None
    assert store["status"] == "ACTIVE"

    # Detail
    get_resp = client.get(f"/api/stores/{store_id}", headers=auth_headers)
    assert get_resp.status_code == 200
    assert get_resp.json()["name"] == "Cửa hàng Điện máy Xanh Mini"

    # Patch update
    patch_resp = client.patch(
        f"/api/stores/{store_id}",
        headers=auth_headers,
        json={"phone": "0987654321", "status": "INACTIVE"},
    )
    assert patch_resp.status_code == 200
    assert patch_resp.json()["phone"] == "0987654321"
    assert patch_resp.json()["status"] == "INACTIVE"
    assert patch_resp.json()["name"] == "Cửa hàng Điện máy Xanh Mini"

    # Soft delete
    del_resp = client.delete(f"/api/stores/{store_id}", headers=auth_headers)
    assert del_resp.status_code == 204

    # Khong con hien thi trong danh sach va chi tiet
    assert client.get(f"/api/stores/{store_id}", headers=auth_headers).status_code == 404
    assert client.patch(
        f"/api/stores/{store_id}",
        headers=auth_headers,
        json={"name": "Khong duoc"},
    ).status_code == 404
    list_resp = client.get("/api/stores", headers=auth_headers)
    assert list_resp.status_code == 200
    assert list_resp.json()["total"] == 0


def test_store_pagination_and_filter(client: TestClient, auth_headers: dict[str, str]) -> None:
    for i in range(1, 6):
        status = "ACTIVE" if i % 2 == 1 else "INACTIVE"
        resp = client.post(
            "/api/stores",
            headers=auth_headers,
            json={"name": f"Shop Số {i}", "status": status},
        )
        assert resp.status_code == 201

    page1 = client.get("/api/stores?page=1&page_size=2", headers=auth_headers)
    assert page1.status_code == 200
    body1 = page1.json()
    assert body1["total"] == 5
    assert body1["total_pages"] == 3
    assert len(body1["items"]) == 2

    active_only = client.get("/api/stores?status=ACTIVE", headers=auth_headers)
    assert active_only.status_code == 200
    assert active_only.json()["total"] == 3

    search_resp = client.get("/api/stores?search=Số 4", headers=auth_headers)
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1
    assert search_resp.json()["items"][0]["name"] == "Shop Số 4"


def test_store_validation_error_shape(client: TestClient, auth_headers: dict[str, str]) -> None:
    resp = client.post("/api/stores", headers=auth_headers, json={"name": "   "})
    assert resp.status_code == 422
    body = resp.json()
    assert "error" in body
    assert body["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(body["error"]["message"], str)
    assert isinstance(body["error"]["details"], list)
