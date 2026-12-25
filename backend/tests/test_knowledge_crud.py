from __future__ import annotations

from fastapi.testclient import TestClient


def _create_store(client: TestClient, headers: dict[str, str], name: str) -> int:
    resp = client.post("/api/stores", headers=headers, json={"name": name})
    assert resp.status_code == 201
    return resp.json()["id"]


def test_faq_crud_normalization_and_isolation(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    store_a = _create_store(client, auth_headers, "Cửa hàng A")
    store_b = _create_store(client, auth_headers, "Cửa hàng B")

    create_resp = client.post(
        f"/api/stores/{store_a}/faqs",
        headers=auth_headers,
        json={
            "question": "Cửa hàng có đổi trả không?",
            "answer": "Hỗ trợ đổi trả trong 7 ngày đầu tiên.",
        },
    )
    assert create_resp.status_code == 201
    faq = create_resp.json()
    assert faq["store_id"] == store_a
    assert faq["normalized_question"] == "cua hang co doi tra khong"
    assert faq["normalized_answer"] == "ho tro doi tra trong 7 ngay dau tien"

    # Store B khong thay du lieu cua Store A
    list_b = client.get(f"/api/stores/{store_b}/faqs", headers=auth_headers)
    assert list_b.status_code == 200
    assert list_b.json()["total"] == 0
    assert client.get(f"/api/stores/{store_b}/faqs/{faq['id']}", headers=auth_headers).status_code == 404

    # Tim kiem khong dau tren Store A
    search_resp = client.get(
        f"/api/stores/{store_a}/faqs?search=doi tra",
        headers=auth_headers,
    )
    assert search_resp.status_code == 200
    assert search_resp.json()["total"] == 1

    # Cap nhat phai cap nhat lai normalized_*
    patch_resp = client.patch(
        f"/api/stores/{store_a}/faqs/{faq['id']}",
        headers=auth_headers,
        json={"answer": "Miễn phí đổi mới trong 15 ngày."},
    )
    assert patch_resp.status_code == 200
    updated = patch_resp.json()
    assert updated["normalized_answer"] == "mien phi doi moi trong 15 ngay"
    assert updated["normalized_question"] == "cua hang co doi tra khong"

    del_resp = client.delete(f"/api/stores/{store_a}/faqs/{faq['id']}", headers=auth_headers)
    assert del_resp.status_code == 204
    assert client.get(f"/api/stores/{store_a}/faqs/{faq['id']}", headers=auth_headers).status_code == 404


def test_product_crud_normalization_and_validation(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    store_a = _create_store(client, auth_headers, "Shop Điện Thoại")
    store_b = _create_store(client, auth_headers, "Shop Mỹ Phẩm")

    # Gia am phai bi tu choi
    bad_resp = client.post(
        f"/api/stores/{store_a}/products",
        headers=auth_headers,
        json={"name": "Lỗi", "price": -1000, "stock_quantity": 1},
    )
    assert bad_resp.status_code == 422
    assert bad_resp.json()["error"]["code"] == "VALIDATION_ERROR"

    create_resp = client.post(
        f"/api/stores/{store_a}/products",
        headers=auth_headers,
        json={
            "name": "iPhone 15 Pro Max",
            "sku": "IP15-PM-256",
            "brand": "Apple",
            "model": "15 Pro Max",
            "variant": "Titan Tự Nhiên 256GB",
            "category": "Điện thoại",
            "description": "Hàng chính hãng VN/A bảo hành 12 tháng.",
            "price": 29990000,
            "stock_quantity": 5,
        },
    )
    assert create_resp.status_code == 201
    product = create_resp.json()
    assert product["price"] == 29990000
    assert product["normalized_name"] == "iphone 15 pro max"
    assert product["normalized_sku"] == "ip15 pm 256"
    assert product["normalized_brand"] == "apple"
    assert product["normalized_model"] == "15 pro max"
    assert product["normalized_variant"] == "titan tu nhien 256gb"
    assert product["normalized_category"] == "dien thoai"
    assert product["normalized_description"] == "hang chinh hang vn a bao hanh 12 thang"

    # Update cap nhat lai normalized_*
    upd_resp = client.patch(
        f"/api/stores/{store_a}/products/{product['id']}",
        headers=auth_headers,
        json={"variant": "Titan Đen 512GB", "price": 34990000},
    )
    assert upd_resp.status_code == 200
    assert upd_resp.json()["normalized_variant"] == "titan den 512gb"
    assert upd_resp.json()["price"] == 34990000

    # Cach ly giua 2 cua hang
    assert client.get(f"/api/stores/{store_b}/products", headers=auth_headers).json()["total"] == 0
    assert client.delete(
        f"/api/stores/{store_b}/products/{product['id']}",
        headers=auth_headers,
    ).status_code == 404

    assert client.delete(
        f"/api/stores/{store_a}/products/{product['id']}",
        headers=auth_headers,
    ).status_code == 204


def test_policy_crud_normalization_and_isolation(
    client: TestClient,
    auth_headers: dict[str, str],
) -> None:
    store_a = _create_store(client, auth_headers, "Shop A")
    store_b = _create_store(client, auth_headers, "Shop B")

    create_resp = client.post(
        f"/api/stores/{store_a}/policies",
        headers=auth_headers,
        json={
            "title": "Chính sách bảo hành mở rộng",
            "content": "Bảo hành 24 tháng đối với lỗi nhà sản xuất.",
        },
    )
    assert create_resp.status_code == 201
    policy = create_resp.json()
    assert policy["normalized_title"] == "chinh sach bao hanh mo rong"
    assert policy["normalized_content"] == "bao hanh 24 thang doi voi loi nha san xuat"

    assert client.get(
        f"/api/stores/{store_b}/policies/{policy['id']}",
        headers=auth_headers,
    ).status_code == 404

    upd = client.put(
        f"/api/stores/{store_a}/policies/{policy['id']}",
        headers=auth_headers,
        json={
            "title": "Chính sách giao hàng hỏa tốc",
            "content": "Giao trong vòng 2 giờ nội thành.",
            "status": "ACTIVE",
        },
    )
    assert upd.status_code == 200
    assert upd.json()["normalized_title"] == "chinh sach giao hang hoa toc"
    assert upd.json()["normalized_content"] == "giao trong vong 2 gio noi thanh"

    assert client.delete(
        f"/api/stores/{store_a}/policies/{policy['id']}",
        headers=auth_headers,
    ).status_code == 204
