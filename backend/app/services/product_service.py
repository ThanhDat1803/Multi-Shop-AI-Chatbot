from __future__ import annotations

import math

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.constants import RecordStatus
from app.core.errors import NotFoundError
from app.core.security import utc_now
from app.core.text import normalize_text
from app.models.knowledge import Product
from app.schemas.knowledge import ProductCreate, ProductUpdate
from app.services.store_service import get_store_or_404


def _apply_normalized(product: Product) -> None:
    product.normalized_name = normalize_text(product.name)
    product.normalized_sku = normalize_text(product.sku)
    product.normalized_brand = normalize_text(product.brand)
    product.normalized_model = normalize_text(product.model)
    product.normalized_variant = normalize_text(product.variant)
    product.normalized_category = normalize_text(product.category)
    product.normalized_description = normalize_text(product.description)


def list_products(
    db: Session,
    store_id: int,
    *,
    page: int = 1,
    page_size: int = 20,
    search: str | None = None,
    category: str | None = None,
    status: RecordStatus | None = None,
) -> tuple[list[Product], int, int]:
    get_store_or_404(db, store_id)
    filters = [Product.store_id == store_id]
    if status is not None:
        filters.append(Product.status == status.value)
    normalized_cat = normalize_text(category)
    if normalized_cat:
        filters.append(Product.normalized_category == normalized_cat)
    normalized_q = normalize_text(search)
    if normalized_q:
        pattern = f"%{normalized_q}%"
        filters.append(
            or_(
                Product.normalized_name.like(pattern),
                Product.normalized_sku.like(pattern),
                Product.normalized_brand.like(pattern),
                Product.normalized_model.like(pattern),
                Product.normalized_variant.like(pattern),
                Product.normalized_category.like(pattern),
                Product.normalized_description.like(pattern),
            )
        )

    total = db.execute(select(func.count(Product.id)).where(*filters)).scalar_one()
    total_pages = math.ceil(total / page_size) if total > 0 else 0
    items = list(
        db.execute(
            select(Product)
            .where(*filters)
            .order_by(Product.updated_at.desc(), Product.id.desc())
            .offset((page - 1) * page_size)
            .limit(page_size)
        )
        .scalars()
        .all()
    )
    return items, total, total_pages


def get_product_or_404(db: Session, store_id: int, product_id: int) -> Product:
    get_store_or_404(db, store_id)
    stmt = select(Product).where(Product.id == product_id, Product.store_id == store_id)
    product = db.execute(stmt).scalar_one_or_none()
    if product is None:
        raise NotFoundError("Không tìm thấy sản phẩm trong cửa hàng này.")
    return product


def create_product(db: Session, store_id: int, payload: ProductCreate) -> Product:
    get_store_or_404(db, store_id)
    product = Product(
        store_id=store_id,
        name=payload.name.strip(),
        sku=payload.sku.strip(),
        brand=payload.brand.strip(),
        model=payload.model.strip(),
        variant=payload.variant.strip(),
        category=payload.category.strip(),
        description=payload.description.strip(),
        price=payload.price,
        stock_quantity=payload.stock_quantity,
        status=payload.status.value,
    )
    _apply_normalized(product)
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


def update_product(
    db: Session,
    store_id: int,
    product_id: int,
    payload: ProductUpdate,
) -> Product:
    product = get_product_or_404(db, store_id, product_id)
    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        if value is None:
            continue
        if field == "status":
            product.status = value.value if isinstance(value, RecordStatus) else value
        elif isinstance(value, str):
            setattr(product, field, value.strip())
        else:
            setattr(product, field, value)
    _apply_normalized(product)
    product.updated_at = utc_now()
    db.commit()
    db.refresh(product)
    return product


def delete_product(db: Session, store_id: int, product_id: int) -> None:
    product = get_product_or_404(db, store_id, product_id)
    db.delete(product)
    db.commit()
