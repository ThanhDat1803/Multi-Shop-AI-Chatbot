from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.constants import DocumentStatus, RecordStatus, SourceType
from app.core.text import (
    GENERIC_INTENT_TOKENS,
    PRODUCT_LIST_PHRASES,
    format_vnd,
    is_product_listing_query,
    normalize_text,
    tokenize_keywords,
)
from app.models.document import Document, KnowledgeChunk
from app.models.knowledge import FAQ, Policy, Product

RELEVANCE_THRESHOLD = 1.8
MAX_PRODUCT_LIST_ITEMS = 20
MAX_TOP_RESULTS_PER_TYPE = 4
MAX_TOTAL_RESULTS = 8
MAX_SNIPPET_LENGTH = 300


@dataclass(frozen=True)
class RetrievedItem:
    source_type: SourceType
    source_id: int
    score: float
    title: str
    content: str
    snippet: str
    page_number: int | None = None
    sheet_name: str | None = None
    price: int | None = None
    stock_quantity: int | None = None
    sku: str | None = None
    brand: str | None = None
    model: str | None = None
    variant: str | None = None
    category: str | None = None
    document_name: str | None = None


@dataclass(frozen=True)
class RetrievalResult:
    is_listing_query: bool
    items: list[RetrievedItem]

    @property
    def has_items(self) -> bool:
        return bool(self.items)

    @property
    def is_product_only(self) -> bool:
        return bool(self.items) and all(
            item.source_type == SourceType.PRODUCT for item in self.items
        )


def _truncate_snippet(text: str, max_len: int = MAX_SNIPPET_LENGTH) -> str:
    cleaned = " ".join(text.strip().split())
    if len(cleaned) <= max_len:
        return cleaned
    return cleaned[: max_len - 3].rstrip() + "..."


def _format_product_fact(product: Product) -> str:
    parts = [f"Sản phẩm: {product.name}"]
    if product.sku:
        parts.append(f"SKU: {product.sku}")
    if product.brand:
        parts.append(f"Thương hiệu: {product.brand}")
    if product.model:
        parts.append(f"Model: {product.model}")
    if product.variant:
        parts.append(f"Phiên bản: {product.variant}")
    if product.category:
        parts.append(f"Danh mục: {product.category}")
    parts.append(f"Giá bán: {format_vnd(product.price)}")
    stock_text = (
        f"Còn {product.stock_quantity} sản phẩm"
        if product.stock_quantity > 0
        else "Hết hàng"
    )
    parts.append(f"Tồn kho: {stock_text}")
    if product.description:
        parts.append(f"Mô tả: {product.description}")
    return "\n".join(parts)


def _product_to_item(product: Product, score: float) -> RetrievedItem:
    content = _format_product_fact(product)
    summary_parts = [f"{format_vnd(product.price)}"]
    summary_parts.append(
        f"Còn {product.stock_quantity}" if product.stock_quantity > 0 else "Hết hàng"
    )
    if product.variant:
        summary_parts.append(product.variant)
    return RetrievedItem(
        source_type=SourceType.PRODUCT,
        source_id=product.id,
        score=score,
        title=product.name,
        content=content,
        snippet=" | ".join(summary_parts),
        price=product.price,
        stock_quantity=product.stock_quantity,
        sku=product.sku or None,
        brand=product.brand or None,
        model=product.model or None,
        variant=product.variant or None,
        category=product.category or None,
    )


def _phrase_in_norm(phrase: str, norm_text: str) -> bool:
    if not phrase or not norm_text:
        return False
    return f" {phrase} " in f" {norm_text} "


def _score_word_sets(
    keywords: list[str],
    core_keywords: set[str],
    primary_norm: str,
    secondary_norm: str,
    primary_weight: float = 2.0,
    secondary_weight: float = 1.0,
    phrase_bonus: float = 2.0,
) -> float:
    """Cham diem khop theo tu nguyen ven va thuong neu khop cum tu lien mach."""
    if not keywords or not core_keywords:
        return 0.0

    primary_words = set(primary_norm.split()) if primary_norm else set()
    secondary_words = set(secondary_norm.split()) if secondary_norm else set()
    alpha_core = {t for t in core_keywords if any(ch.isalpha() for ch in t)}

    matched_core = 0
    matched_alpha = 0
    score = 0.0
    for token in keywords:
        is_generic = token in GENERIC_INTENT_TOKENS
        token_factor = 0.35 if is_generic else 1.0
        matched = False
        if token in primary_words:
            score += primary_weight * token_factor
            matched = True
        elif token in secondary_words:
            score += secondary_weight * token_factor
            matched = True
        if matched and not is_generic:
            matched_core += 1
            if any(ch.isalpha() for ch in token):
                matched_alpha += 1

    # Khong tinh la lien quan neu khong khop duoc it nhat 1 tu khoa cot loi
    if matched_core == 0:
        return 0.0
    # Tranh trung hop chi khop moi con so (vd: '15' trong '15 phut' khop voi 'iPhone 15 Pro Max')
    if alpha_core and matched_alpha == 0:
        return 0.0

    # Thuong neu co cum 2 tu lien tiep tu cau hoi xuat hien nguyen ven
    has_bigram = False
    if len(keywords) >= 2:
        for idx in range(len(keywords) - 1):
            t1, t2 = keywords[idx], keywords[idx + 1]
            if t1 in GENERIC_INTENT_TOKENS and t2 in GENERIC_INTENT_TOKENS:
                continue
            bigram = f"{t1} {t2}"
            if _phrase_in_norm(bigram, primary_norm):
                score += phrase_bonus
                has_bigram = True
                break
            if _phrase_in_norm(bigram, secondary_norm):
                score += phrase_bonus * 0.5
                has_bigram = True
                break

    # Neu cau hoi dai (>= 3 tu khoa cot loi) ma chi khop rai rac mot vai tu khong tao thanh cum lien mach -> loai bo nhieu
    if len(core_keywords) >= 3 and matched_core < len(core_keywords) and not has_bigram:
        return 0.0

    # Thuong ty le phu tu khoa cot loi
    coverage = matched_core / len(core_keywords)
    score += coverage * 1.2

    return score


def _strip_listing_phrases(question: str) -> str:
    norm = normalize_text(question)
    padded = f" {norm} "
    for phrase in PRODUCT_LIST_PHRASES:
        padded = padded.replace(f" {phrase} ", " ")
    return " ".join(padded.split())


def retrieve_store_knowledge(db: Session, store_id: int, question: str) -> RetrievalResult:
    """Truy xuat kien thuc theo store_id, bo tu dung, khop nguyen tu va loc nguong."""
    listing = is_product_listing_query(question)
    query_for_scoring = _strip_listing_phrases(question) if listing else question
    keywords = tokenize_keywords(query_for_scoring)
    core_keywords = {t for t in keywords if t not in GENERIC_INTENT_TOKENS}

    product_items: list[RetrievedItem] = []
    faq_items: list[RetrievedItem] = []
    policy_items: list[RetrievedItem] = []
    chunk_items: list[RetrievedItem] = []

    if listing:
        active_products = list(
            db.execute(
                select(Product)
                .where(
                    Product.store_id == store_id,
                    Product.status == RecordStatus.ACTIVE.value,
                )
                .order_by(Product.name.asc(), Product.id.asc())
                .limit(MAX_PRODUCT_LIST_ITEMS)
            )
            .scalars()
            .all()
        )
        for prod in active_products:
            product_items.append(_product_to_item(prod, score=10.0))
    elif core_keywords:
        products = list(
            db.execute(
                select(Product).where(
                    Product.store_id == store_id,
                    Product.status == RecordStatus.ACTIVE.value,
                )
            )
            .scalars()
            .all()
        )
        for prod in products:
            primary_norm = " ".join(
                part
                for part in (
                    prod.normalized_name,
                    prod.normalized_sku,
                    prod.normalized_brand,
                    prod.normalized_model,
                    prod.normalized_variant,
                )
                if part
            )
            secondary_norm = " ".join(
                part
                for part in (prod.normalized_category, prod.normalized_description)
                if part
            )
            score = _score_word_sets(
                keywords=keywords,
                core_keywords=core_keywords,
                primary_norm=primary_norm,
                secondary_norm=secondary_norm,
                primary_weight=2.2,
                secondary_weight=1.0,
                phrase_bonus=2.5,
            )
            # Thuong manh neu trung khop nguyen ten/SKU/model san pham
            norm_q = normalize_text(question)
            for exact_field in (prod.normalized_name, prod.normalized_sku, prod.normalized_model):
                if exact_field and len(exact_field) >= 3 and _phrase_in_norm(exact_field, norm_q):
                    score += 3.0
                    break
            if score >= RELEVANCE_THRESHOLD:
                product_items.append(_product_to_item(prod, score=score))

    if core_keywords:
        faqs = list(
            db.execute(
                select(FAQ).where(
                    FAQ.store_id == store_id,
                    FAQ.status == RecordStatus.ACTIVE.value,
                )
            )
            .scalars()
            .all()
        )
        for faq in faqs:
            score = _score_word_sets(
                keywords=keywords,
                core_keywords=core_keywords,
                primary_norm=faq.normalized_question,
                secondary_norm=faq.normalized_answer,
                primary_weight=2.0,
                secondary_weight=1.0,
                phrase_bonus=2.0,
            )
            if score >= RELEVANCE_THRESHOLD:
                faq_items.append(
                    RetrievedItem(
                        source_type=SourceType.FAQ,
                        source_id=faq.id,
                        score=score,
                        title=faq.question,
                        content=f"Hỏi: {faq.question}\nĐáp: {faq.answer}",
                        snippet=_truncate_snippet(faq.answer),
                    )
                )

        policies = list(
            db.execute(
                select(Policy).where(
                    Policy.store_id == store_id,
                    Policy.status == RecordStatus.ACTIVE.value,
                )
            )
            .scalars()
            .all()
        )
        for policy in policies:
            score = _score_word_sets(
                keywords=keywords,
                core_keywords=core_keywords,
                primary_norm=policy.normalized_title,
                secondary_norm=policy.normalized_content,
                primary_weight=2.1,
                secondary_weight=1.0,
                phrase_bonus=2.2,
            )
            if score >= RELEVANCE_THRESHOLD:
                policy_items.append(
                    RetrievedItem(
                        source_type=SourceType.POLICY,
                        source_id=policy.id,
                        score=score,
                        title=policy.title,
                        content=f"Chính sách: {policy.title}\n{policy.content}",
                        snippet=_truncate_snippet(policy.content),
                    )
                )

        chunk_rows = db.execute(
            select(KnowledgeChunk, Document.file_name)
            .join(Document, KnowledgeChunk.document_id == Document.id)
            .where(
                KnowledgeChunk.store_id == store_id,
                Document.store_id == store_id,
                Document.status == DocumentStatus.COMPLETED.value,
            )
        ).all()
        for chunk, doc_name in chunk_rows:
            score = _score_word_sets(
                keywords=keywords,
                core_keywords=core_keywords,
                primary_norm=chunk.normalized_content,
                secondary_norm="",
                primary_weight=1.6,
                secondary_weight=0.0,
                phrase_bonus=2.0,
            )
            if score >= RELEVANCE_THRESHOLD:
                label = doc_name
                if chunk.page_number is not None:
                    label = f"{doc_name} (Trang {chunk.page_number})"
                elif chunk.sheet_name:
                    label = f"{doc_name} (Sheet {chunk.sheet_name})"
                chunk_items.append(
                    RetrievedItem(
                        source_type=SourceType.CHUNK,
                        source_id=chunk.id,
                        score=score,
                        title=label,
                        content=f"Tài liệu {label}:\n{chunk.content}",
                        snippet=_truncate_snippet(chunk.content),
                        page_number=chunk.page_number,
                        sheet_name=chunk.sheet_name,
                        document_name=doc_name,
                    )
                )

    product_items.sort(key=lambda i: (-i.score, i.source_id))
    faq_items.sort(key=lambda i: (-i.score, i.source_id))
    policy_items.sort(key=lambda i: (-i.score, i.source_id))
    chunk_items.sort(key=lambda i: (-i.score, i.source_id))

    if listing:
        non_product = (
            faq_items[:MAX_TOP_RESULTS_PER_TYPE]
            + policy_items[:MAX_TOP_RESULTS_PER_TYPE]
            + chunk_items[:MAX_TOP_RESULTS_PER_TYPE]
        )
        non_product.sort(key=lambda i: (-i.score, i.source_id))
        combined = product_items + non_product[:4]
        return RetrievalResult(is_listing_query=True, items=combined)

    capped_groups = (
        product_items[:MAX_TOP_RESULTS_PER_TYPE]
        + faq_items[:MAX_TOP_RESULTS_PER_TYPE]
        + policy_items[:MAX_TOP_RESULTS_PER_TYPE]
        + chunk_items[:MAX_TOP_RESULTS_PER_TYPE]
    )
    capped_groups.sort(key=lambda i: (-i.score, i.source_id))
    selected = capped_groups[:MAX_TOTAL_RESULTS]
    return RetrievalResult(is_listing_query=False, items=selected)
