import base64
from datetime import datetime, timezone
from decimal import Decimal
from uuid import UUID
from fastapi import APIRouter, Depends, HTTPException, Query, Response, status
from sqlalchemy import and_, select, tuple_
from sqlalchemy.orm import Session
from app.cache import cache_product, get_cached_product, invalidate_product
from app.db import get_db
from app.models import Product
from app.schemas import ProductCreate, ProductPatch, ProductRead, ProductPage, ProductReplace

router = APIRouter(prefix="/products", tags=["products"])

def encode_cursor(created_at: datetime, product_id: UUID) -> str:
    raw = f"{created_at.isoformat()}|{product_id}"
    return base64.urlsafe_b64encode(raw.encode()).decode().rstrip("=")

def decode_cursor(cursor: str) -> tuple[datetime, UUID]:
    try:
        padded = cursor + "=" * (-len(cursor) % 4)
        raw = base64.urlsafe_b64decode(padded.encode()).decode()
        timestamp, product_id = raw.split("|", 1)
        return datetime.fromisoformat(timestamp), UUID(product_id)
    except Exception as exc:
        raise HTTPException(status_code=400, detail="Invalid pagination cursor") from exc

@router.post("", response_model=ProductRead, status_code=status.HTTP_201_CREATED)
def create_product(payload: ProductCreate, db: Session = Depends(get_db)):
    product = Product(**payload.model_dump())
    db.add(product)
    db.commit()
    db.refresh(product)
    return product

@router.get("", response_model=ProductPage)
def list_products(
    category: str | None = None,
    min_price: Decimal | None = Query(default=None, ge=0),
    max_price: Decimal | None = Query(default=None, ge=0),
    limit: int = Query(default=20, ge=1, le=100),
    cursor: str | None = None,
    db: Session = Depends(get_db),
):
    if min_price is not None and max_price is not None and min_price > max_price:
        raise HTTPException(status_code=400, detail="min_price cannot exceed max_price")

    conditions = []
    if category:
        conditions.append(Product.category == category)
    if min_price is not None:
        conditions.append(Product.price >= min_price)
    if max_price is not None:
        conditions.append(Product.price <= max_price)
    if cursor:
        created_at, product_id = decode_cursor(cursor)
        conditions.append(tuple_(Product.created_at, Product.id) < tuple_(created_at, product_id))

    stmt = select(Product)
    if conditions:
        stmt = stmt.where(and_(*conditions))
    stmt = stmt.order_by(Product.created_at.desc(), Product.id.desc()).limit(limit + 1)
    rows = list(db.scalars(stmt))
    has_more = len(rows) > limit
    items = rows[:limit]
    next_cursor = encode_cursor(items[-1].created_at, items[-1].id) if has_more and items else None
    return ProductPage(items=items, next_cursor=next_cursor, limit=limit)

@router.get("/{product_id}", response_model=ProductRead)
def get_product(product_id: UUID, db: Session = Depends(get_db)):
    cached = get_cached_product(product_id)
    if cached:
        return cached
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    result = ProductRead.model_validate(product)
    cache_product(product_id, result.model_dump(mode="json"))
    return result

@router.put("/{product_id}", response_model=ProductRead)
def replace_product(product_id: UUID, payload: ProductReplace, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    for key, value in payload.model_dump().items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    invalidate_product(product_id)
    return product

@router.patch("/{product_id}", response_model=ProductRead)
def patch_product(product_id: UUID, payload: ProductPatch, db: Session = Depends(get_db)):
    changes = payload.model_dump(exclude_unset=True)
    if not changes:
        raise HTTPException(status_code=400, detail="At least one field must be supplied")
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    for key, value in changes.items():
        setattr(product, key, value)
    db.commit()
    db.refresh(product)
    invalidate_product(product_id)
    return product

@router.delete("/{product_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_product(product_id: UUID, db: Session = Depends(get_db)):
    product = db.get(Product, product_id)
    if not product:
        raise HTTPException(status_code=404, detail="Product not found")
    db.delete(product)
    db.commit()
    invalidate_product(product_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
