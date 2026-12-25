from __future__ import annotations

from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import DocumentStatus, RecordStatus, StoreStatus
from app.core.database import SessionLocal
from app.core.text import normalize_text
from app.models import Document, FAQ, KnowledgeChunk, Policy, Product, Store
from app.services.chunking_service import build_chunks_from_sections
from app.services.file_storage import generate_stored_name, save_uploaded_bytes
from app.services.parsers.base import ExtractedSection


def _create_or_get_store(db: Session, data: dict[str, str]) -> tuple[Store, bool]:
    existing = db.execute(
        select(Store).where(Store.name == data["name"], Store.deleted_at.is_(None))
    ).scalar_one_or_none()
    if existing is not None:
        return existing, False
    store = Store(
        name=data["name"],
        description=data["description"],
        address=data["address"],
        opening_hours=data["opening_hours"],
        phone=data["phone"],
        status=StoreStatus.ACTIVE.value,
    )
    db.add(store)
    db.flush()
    return store, True


def _seed_store_bundle(
    db: Session,
    store: Store,
    *,
    products: list[dict],
    faqs: list[dict],
    policies: list[dict],
    sample_doc: dict[str, str],
    upload_dir: Path | None = None,
) -> None:
    for item in products:
        prod = Product(
            store_id=store.id,
            name=item["name"],
            sku=item.get("sku", ""),
            brand=item.get("brand", ""),
            model=item.get("model", ""),
            variant=item.get("variant", ""),
            category=item.get("category", ""),
            description=item.get("description", ""),
            price=item["price"],
            stock_quantity=item["stock_quantity"],
            status=item.get("status", RecordStatus.ACTIVE.value),
            normalized_name=normalize_text(item["name"]),
            normalized_sku=normalize_text(item.get("sku", "")),
            normalized_brand=normalize_text(item.get("brand", "")),
            normalized_model=normalize_text(item.get("model", "")),
            normalized_variant=normalize_text(item.get("variant", "")),
            normalized_category=normalize_text(item.get("category", "")),
            normalized_description=normalize_text(item.get("description", "")),
        )
        db.add(prod)

    for item in faqs:
        db.add(
            FAQ(
                store_id=store.id,
                question=item["question"],
                answer=item["answer"],
                normalized_question=normalize_text(item["question"]),
                normalized_answer=normalize_text(item["answer"]),
                status=RecordStatus.ACTIVE.value,
            )
        )

    for item in policies:
        db.add(
            Policy(
                store_id=store.id,
                title=item["title"],
                content=item["content"],
                normalized_title=normalize_text(item["title"]),
                normalized_content=normalize_text(item["content"]),
                status=RecordStatus.ACTIVE.value,
            )
        )

    raw_bytes = sample_doc["content"].encode("utf-8")
    stored_name = generate_stored_name(".txt")
    save_uploaded_bytes(stored_name, raw_bytes, upload_dir=upload_dir)

    doc = Document(
        store_id=store.id,
        file_name=sample_doc["file_name"],
        stored_name=stored_name,
        file_type="txt",
        size=len(raw_bytes),
        status=DocumentStatus.COMPLETED.value,
        error_message=None,
    )
    db.add(doc)
    db.flush()

    drafts = build_chunks_from_sections([ExtractedSection(text=sample_doc["content"])])
    for draft in drafts:
        db.add(
            KnowledgeChunk(
                store_id=store.id,
                document_id=doc.id,
                chunk_index=draft.chunk_index,
                content=draft.content,
                normalized_content=draft.normalized_content,
                page_number=draft.page_number,
                sheet_name=draft.sheet_name,
            )
        )


TECHZONE_DATA = {
    "store": {
        "name": "TechZone Quận 1",
        "description": "Cửa hàng điện thoại chính hãng, tai nghe và phụ kiện công nghệ.",
        "address": "123 Lê Lợi, Phường Bến Nghé, Quận 1, TP.HCM",
        "opening_hours": "08:30 - 21:30 hằng ngày",
        "phone": "0901 234 567",
    },
    "products": [
        {
            "name": "iPhone 15 Pro Max",
            "sku": "TZ-IP15PM-256",
            "brand": "Apple",
            "model": "15 Pro Max",
            "variant": "256GB Titan Tự Nhiên",
            "category": "Điện thoại",
            "description": "Hàng chính hãng VN/A, màn hình OLED 6.7 inch, chip A17 Pro, khung titan.",
            "price": 29990000,
            "stock_quantity": 8,
        },
        {
            "name": "Samsung Galaxy S24 Ultra",
            "sku": "TZ-S24U-512",
            "brand": "Samsung",
            "model": "S24 Ultra",
            "variant": "512GB Xám Titan",
            "category": "Điện thoại",
            "description": "Tích hợp bút S Pen, camera 200MP, màn hình Dynamic AMOLED 2X.",
            "price": 27490000,
            "stock_quantity": 5,
        },
        {
            "name": "AirPods Pro 2 USB-C",
            "sku": "TZ-APP2-USBC",
            "brand": "Apple",
            "model": "AirPods Pro 2",
            "variant": "Cổng sạc USB-C",
            "category": "Tai nghe",
            "description": "Chống ồn chủ động ANC, âm thanh không gian, hộp sạc MagSafe.",
            "price": 5790000,
            "stock_quantity": 15,
        },
        {
            "name": "Củ sạc Anker 65W GaN",
            "sku": "TZ-ANK-65W",
            "brand": "Anker",
            "model": "Nano II 65W",
            "variant": "Màu đen 3 cổng",
            "category": "Phụ kiện",
            "description": "Sạc nhanh laptop và điện thoại cùng lúc, thiết kế nhỏ gọn.",
            "price": 890000,
            "stock_quantity": 0,
        },
        {
            "name": "iPhone 12 Cũ",
            "sku": "TZ-IP12-OLD",
            "brand": "Apple",
            "model": "12",
            "variant": "64GB Đen",
            "category": "Điện thoại",
            "description": "Máy đã qua sử dụng, tạm ngừng kinh doanh.",
            "price": 8500000,
            "stock_quantity": 1,
            "status": RecordStatus.INACTIVE.value,
        },
    ],
    "faqs": [
        {
            "question": "TechZone có giao hàng hỏa tốc nội thành không?",
            "answer": "Có, TechZone giao hỏa tốc nội thành TP.HCM trong vòng 2 giờ với phí 30.000đ. Đơn từ 5.000.000đ được miễn phí giao hàng.",
        },
        {
            "question": "Cửa hàng có hỗ trợ trả góp 0% không?",
            "answer": "TechZone hỗ trợ trả góp 0% qua thẻ tín dụng kỳ hạn 6 hoặc 12 tháng cho hóa đơn từ 3.000.000đ.",
        },
        {
            "question": "Giờ tiếp nhận bảo hành kỹ thuật là khi nào?",
            "answer": "Bộ phận kỹ thuật tiếp nhận bảo hành từ 09:00 đến 20:00 mỗi ngày tại cửa hàng TechZone Quận 1.",
        },
    ],
    "policies": [
        {
            "title": "Chính sách bảo hành điện thoại",
            "content": "Tất cả điện thoại và tai nghe chính hãng tại TechZone được bảo hành 12 tháng theo tiêu chuẩn hãng. Lỗi phần cứng do nhà sản xuất trong 30 ngày đầu sẽ được đổi mới 1-1.",
        },
        {
            "title": "Chính sách đổi trả và hoàn tiền TechZone",
            "content": "Khách hàng được đổi trả trong 7 ngày nếu sản phẩm còn nguyên hộp, đầy đủ phụ kiện và không trầy xước. Hoàn tiền qua chuyển khoản trong vòng 3 ngày làm việc.",
        },
    ],
    "sample_doc": {
        "file_name": "huong-dan-bao-hanh-techzone.txt",
        "content": (
            "Hướng dẫn kích hoạt và tra cứu bảo hành tại TechZone Quận 1.\n"
            "Khách hàng cần giữ hóa đơn điện tử hoặc cung cấp số điện thoại mua hàng và mã IMEI/serial của thiết bị.\n"
            "Các lỗi rơi vỡ, vào nước hoặc tự ý tháo mở máy sẽ không nằm trong phạm vi bảo hành tiêu chuẩn."
        ),
    },
}

MOC_SPA_DATA = {
    "store": {
        "name": "Mộc Spa & Mỹ Phẩm",
        "description": "Cửa hàng mỹ phẩm thiên nhiên, chăm sóc da dịu nhẹ cho da nhạy cảm.",
        "address": "45 Nguyễn Thị Minh Khai, Quận 3, TP.HCM",
        "opening_hours": "09:00 - 21:00 hằng ngày",
        "phone": "0988 765 432",
    },
    "products": [
        {
            "name": "Serum Vitamin C Sáng Da 30ml",
            "sku": "MS-VITC-30",
            "brand": "Mộc Nature",
            "model": "VitC Pure",
            "variant": "Chai thủy tinh 30ml",
            "category": "Serum",
            "description": "Hỗ trợ làm đều màu da, mờ thâm mụn, kết cấu thấm nhanh không bết rít.",
            "price": 420000,
            "stock_quantity": 20,
        },
        {
            "name": "Kem Chống Nắng Dịu Nhẹ SPF50+",
            "sku": "MS-KCN-50",
            "brand": "Mộc Nature",
            "model": "SunCalm",
            "variant": "Tuýp 50ml PA++++",
            "category": "Chống nắng",
            "description": "Bảo vệ da phổ rộng UVA/UVB, không cồn, không hương liệu, hợp da nhạy cảm.",
            "price": 350000,
            "stock_quantity": 12,
        },
        {
            "name": "Sữa Rửa Mặt Hoa Cúc 150ml",
            "sku": "MS-SRM-150",
            "brand": "Mộc Nature",
            "model": "Chamomile Gentle",
            "variant": "Chai 150ml",
            "category": "Làm sạch",
            "description": "Độ pH 5.5 dịu nhẹ, làm sạch bụi bẩn và dầu thừa mà không gây khô căng.",
            "price": 245000,
            "stock_quantity": 18,
        },
        {
            "name": "Mặt Nạ Ngủ Cấp Ẩm Trà Xanh",
            "sku": "MS-MN-100",
            "brand": "Mộc Nature",
            "model": "GreenTea Mask",
            "variant": "Hũ 100g",
            "category": "Dưỡng ẩm",
            "description": "Bổ sung độ ẩm ban đêm, làm dịu da mẩn đỏ sau khi đi nắng.",
            "price": 390000,
            "stock_quantity": 6,
        },
    ],
    "faqs": [
        {
            "question": "Da nhạy cảm có dùng được sản phẩm Mộc Spa không?",
            "answer": "Các dòng sản phẩm Mộc Nature đều không chứa cồn khô và paraben, phù hợp cho da nhạy cảm. Bạn nên thử trước trên vùng da nhỏ sau tai trong 24 giờ.",
        },
        {
            "question": "Phí vận chuyển toàn quốc của Mộc Spa là bao nhiêu?",
            "answer": "Đồng giá vận chuyển 25.000đ toàn quốc. Đơn hàng từ 500.000đ được miễn phí giao hàng.",
        },
        {
            "question": "Làm sao kiểm tra mỹ phẩm chính hãng?",
            "answer": "Mỗi sản phẩm Mộc Spa đều có tem niêm phong và mã lô sản xuất in ở đáy hộp để đối chiếu trực tiếp qua hotline cửa hàng.",
        },
    ],
    "policies": [
        {
            "title": "Chính sách đổi trả mỹ phẩm",
            "content": "Mộc Spa hỗ trợ đổi trả trong 7 ngày kể từ ngày nhận hàng đối với sản phẩm còn nguyên tem seal, chưa mở nắp hoặc bị lỗi rò rỉ khi vận chuyển.",
        },
        {
            "title": "Chính sách tích điểm thành viên",
            "content": "Mỗi 100.000đ mua sắm tại Mộc Spa được cộng 1 điểm. Đủ 20 điểm được đổi phiếu giảm giá 50.000đ cho đơn kế tiếp.",
        },
    ],
    "sample_doc": {
        "file_name": "quy-trinh-cham-soc-da-moc-spa.txt",
        "content": (
            "Quy trình chăm sóc da cơ bản buổi sáng cùng Mộc Spa.\n"
            "Bước 1: Làm sạch bằng sữa rửa mặt hoa cúc pH 5.5.\n"
            "Bước 2: Thoa Serum Vitamin C và chờ 2 phút cho thẩm thấu.\n"
            "Bước 3: Thoa kem chống nắng SPF50+ PA++++ trước khi ra ngoài 15 phút."
        ),
    },
}


def seed_demo_data(db: Session, upload_dir: Path | None = None) -> dict[str, int]:
    """Nap du lieu mau cho 2 cua hang khac nganh, idempotent theo ten cua hang."""
    created_count = 0
    store_ids: dict[str, int] = {}

    for key, bundle in (("techzone", TECHZONE_DATA), ("moc_spa", MOC_SPA_DATA)):
        store, created = _create_or_get_store(db, bundle["store"])
        store_ids[key] = store.id
        if created:
            _seed_store_bundle(
                db,
                store,
                products=bundle["products"],
                faqs=bundle["faqs"],
                policies=bundle["policies"],
                sample_doc=bundle["sample_doc"],
                upload_dir=upload_dir,
            )
            created_count += 1

    db.commit()
    return {
        "created_stores": created_count,
        "techzone_store_id": store_ids["techzone"],
        "moc_spa_store_id": store_ids["moc_spa"],
    }


def main() -> int:
    with SessionLocal() as db:
        result = seed_demo_data(db)
    print(
        f"Hoàn tất nạp dữ liệu mẫu: tạo mới {result['created_stores']} cửa hàng "
        f"(TechZone ID={result['techzone_store_id']}, Mộc Spa ID={result['moc_spa_store_id']})."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
