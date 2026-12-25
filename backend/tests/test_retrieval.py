from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.constants import DocumentStatus, RecordStatus, SourceType
from app.core.text import is_product_listing_query, normalize_text, tokenize_keywords
from app.models import Document, FAQ, KnowledgeChunk, Policy, Product, Store
from app.services.retrieval_service import retrieve_store_knowledge


def _seed_store(db: Session, name: str) -> Store:
    store = Store(name=name)
    db.add(store)
    db.flush()
    return store


def test_tokenize_keywords_keeps_business_terms() -> None:
    # 'bao' trong 'bao hanh' KHONG duoc bi xoa boi stopword 'bao nhieu'/'bao lau'
    assert tokenize_keywords("Chính sách bảo hành bao lâu?") == ["chinh", "sach", "bao", "hanh"]
    assert tokenize_keywords("iPhone 15 giá bao nhiêu?") == ["iphone", "15", "gia"]
    assert is_product_listing_query("Cửa hàng có những sản phẩm nào?")
    assert is_product_listing_query("Shop đang bán gì vậy?")
    assert not is_product_listing_query("iPhone 15 giá bao nhiêu?")


def test_whole_word_matching_prevents_substring_false_positive(db_session: Session) -> None:
    store = _seed_store(db_session, "Shop Tai Nghe")
    prod = Product(
        store_id=store.id,
        name="Tai nghe Bluetooth",
        description="Chất âm trong trẻo",
        price=500000,
        stock_quantity=10,
        status=RecordStatus.ACTIVE.value,
        normalized_name=normalize_text("Tai nghe Bluetooth"),
        normalized_description=normalize_text("Chất âm trong trẻo"),
    )
    # Ban ghi chua tu 'taikhoan' (khong phai tu nguyen ven 'tai') khong duoc khop 'tai'
    faq_noise = FAQ(
        store_id=store.id,
        question="Cách tạo taikhoan mới?",
        answer="Nhấn nút đăng ký.",
        normalized_question=normalize_text("Cách tạo taikhoan mới?"),
        normalized_answer=normalize_text("Nhấn nút đăng ký."),
        status=RecordStatus.ACTIVE.value,
    )
    db_session.add_all([prod, faq_noise])
    db_session.commit()

    result = retrieve_store_knowledge(db_session, store.id, "tai nghe bluetooth")
    assert result.is_product_only
    assert [i.source_id for i in result.items] == [prod.id]

    no_hit = retrieve_store_knowledge(db_session, store.id, "mua máy giặt cửa ngang")
    assert not no_hit.has_items


def test_retrieval_respects_store_status_and_document_completion(db_session: Session) -> None:
    store_a = _seed_store(db_session, "Store A")
    store_b = _seed_store(db_session, "Store B")

    p_active = Product(
        store_id=store_a.id,
        name="Áo khoác gió",
        price=350000,
        stock_quantity=4,
        status=RecordStatus.ACTIVE.value,
        normalized_name=normalize_text("Áo khoác gió"),
    )
    p_inactive = Product(
        store_id=store_a.id,
        name="Áo khoác cũ",
        price=150000,
        stock_quantity=0,
        status=RecordStatus.INACTIVE.value,
        normalized_name=normalize_text("Áo khoác cũ"),
    )
    p_store_b = Product(
        store_id=store_b.id,
        name="Áo khoác Store B",
        price=999000,
        stock_quantity=2,
        status=RecordStatus.ACTIVE.value,
        normalized_name=normalize_text("Áo khoác Store B"),
    )
    doc_failed = Document(
        store_id=store_a.id,
        file_name="bad.txt",
        stored_name="bad-uuid.txt",
        file_type="txt",
        size=10,
        status=DocumentStatus.FAILED.value,
    )
    doc_ok = Document(
        store_id=store_a.id,
        file_name="huong-dan.txt",
        stored_name="ok-uuid.txt",
        file_type="txt",
        size=50,
        status=DocumentStatus.COMPLETED.value,
    )
    db_session.add_all([p_active, p_inactive, p_store_b, doc_failed, doc_ok])
    db_session.flush()

    db_session.add_all(
        [
            KnowledgeChunk(
                store_id=store_a.id,
                document_id=doc_failed.id,
                chunk_index=0,
                content="Hướng dẫn giặt áo khoác",
                normalized_content=normalize_text("Hướng dẫn giặt áo khoác"),
            ),
            KnowledgeChunk(
                store_id=store_a.id,
                document_id=doc_ok.id,
                chunk_index=0,
                content="Nên giặt tay áo khoác với nước lạnh",
                normalized_content=normalize_text("Nên giặt tay áo khoác với nước lạnh"),
            ),
            Policy(
                store_id=store_b.id,
                title="Chính sách đổi trả áo khoác",
                content="Chỉ áp dụng cho Store B.",
                normalized_title=normalize_text("Chính sách đổi trả áo khoác"),
                normalized_content=normalize_text("Chỉ áp dụng cho Store B."),
                status=RecordStatus.ACTIVE.value,
            ),
        ]
    )
    db_session.commit()

    listing = retrieve_store_knowledge(db_session, store_a.id, "Có những sản phẩm nào?")
    assert listing.is_listing_query
    assert listing.is_product_only
    assert [i.source_id for i in listing.items] == [p_active.id]

    mixed = retrieve_store_knowledge(db_session, store_a.id, "giặt áo khoác")
    types = {(i.source_type, i.source_id) for i in mixed.items}
    assert (SourceType.PRODUCT, p_active.id) in types
    assert (SourceType.PRODUCT, p_inactive.id) not in types
    assert (SourceType.PRODUCT, p_store_b.id) not in types
    # Chi chunk cua doc COMPLETED moi duoc tra ve
    chunk_hits = [i for i in mixed.items if i.source_type == SourceType.CHUNK]
    assert len(chunk_hits) == 1
    assert "nuoc lanh" in normalize_text(chunk_hits[0].snippet)
