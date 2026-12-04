import math
from typing import Literal
from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile
from sqlalchemy import and_, func, or_, select
from sqlalchemy.orm import Session, selectinload
from database.db import get_db
from models import (Brand, Category, OrderItem, Product, ProductColor,
                    ProductImage, ProductSize)
from schemas.catalog import *
from auth.security import admin_only
from services.uploads import save_image
from utils.slug import slugify

router = APIRouter(prefix="/api", tags=["Catalog"])
admin = APIRouter(prefix="/admin", tags=["Admin Catalog"], dependencies=[Depends(admin_only)])

def unique_slug(db, model, text, exclude_id=None):
    base = slug = slugify(text); n = 2
    while True:
        found = db.scalar(select(model.id).where(model.slug == slug))
        if found is None or found == exclude_id:
            return slug
        slug = f"{base}-{n}"; n += 1

def get_or_404(db, model, id_, label):
    obj = db.get(model, id_)
    if not obj:
        raise HTTPException(404, f"{label} not found")
    return obj

# ---------- Categories ----------
@router.get("/categories", response_model=list[CategoryOut])
def list_categories(db: Session = Depends(get_db)):
    return db.scalars(select(Category).order_by(Category.name)).all()

@admin.post("/categories", response_model=CategoryOut, status_code=201)
def create_category(data: CategoryIn, db: Session = Depends(get_db)):
    if db.scalar(select(Category.id).where(Category.name == data.name)):
        raise HTTPException(409, "Category already exists")
    c = Category(name=data.name, image_url=data.image_url, slug=unique_slug(db, Category, data.name))
    db.add(c); db.commit(); db.refresh(c)
    return c

@admin.put("/categories/{id}", response_model=CategoryOut)
def update_category(id: int, data: CategoryIn, db: Session = Depends(get_db)):
    c = get_or_404(db, Category, id, "Category")
    c.name, c.image_url = data.name, data.image_url
    c.slug = unique_slug(db, Category, data.name, id)
    db.commit(); db.refresh(c)
    return c

@admin.delete("/categories/{id}", status_code=204)
def delete_category(id: int, db: Session = Depends(get_db)):
    c = get_or_404(db, Category, id, "Category")
    if db.scalar(select(Product.id).where(Product.category_id == id)):
        raise HTTPException(409, "Category has products; move or delete them first")
    db.delete(c); db.commit()

# ---------- Brands ----------
@router.get("/brands", response_model=list[BrandOut])
def list_brands(db: Session = Depends(get_db)):
    return db.scalars(select(Brand).order_by(Brand.name)).all()

@admin.post("/brands", response_model=BrandOut, status_code=201)
def create_brand(data: BrandIn, db: Session = Depends(get_db)):
    if db.scalar(select(Brand.id).where(Brand.name == data.name)):
        raise HTTPException(409, "Brand already exists")
    b = Brand(**data.model_dump()); db.add(b); db.commit(); db.refresh(b)
    return b

@admin.put("/brands/{id}", response_model=BrandOut)
def update_brand(id: int, data: BrandIn, db: Session = Depends(get_db)):
    b = get_or_404(db, Brand, id, "Brand")
    for k, v in data.model_dump().items(): setattr(b, k, v)
    db.commit(); db.refresh(b)
    return b

@admin.delete("/brands/{id}", status_code=204)
def delete_brand(id: int, db: Session = Depends(get_db)):
    b = get_or_404(db, Brand, id, "Brand")
    if db.scalar(select(Product.id).where(Product.brand_id == id)):
        raise HTTPException(409, "Brand has products; reassign them first")
    db.delete(b); db.commit()

# ---------- Products ----------
def search_products(db, active_only, q, category, brand_id, min_price, max_price,
                    size, color, featured, sort, page, page_size):
    stmt = select(Product)
    if active_only: stmt = stmt.where(Product.is_active.is_(True))
    if q: stmt = stmt.where(or_(Product.name.ilike(f"%{q}%"), Product.description.ilike(f"%{q}%")))
    if category: stmt = stmt.join(Category, Category.id == Product.category_id).where(Category.slug == category)
    if brand_id: stmt = stmt.where(Product.brand_id == brand_id)
    price = func.coalesce(Product.discount_price, Product.price)
    if min_price is not None: stmt = stmt.where(price >= min_price)
    if max_price is not None: stmt = stmt.where(price <= max_price)
    if size: stmt = stmt.where(Product.sizes.any(and_(ProductSize.size == size, ProductSize.stock > 0)))
    if color: stmt = stmt.where(Product.colors.any(ProductColor.name.ilike(color)))
    if featured is not None: stmt = stmt.where(Product.is_featured.is_(featured))
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    if sort == "price_asc": stmt = stmt.order_by(price.asc())
    elif sort == "price_desc": stmt = stmt.order_by(price.desc())
    elif sort == "popular":
        sold = select(OrderItem.product_id, func.sum(OrderItem.quantity).label("n")).group_by(OrderItem.product_id).subquery()
        stmt = stmt.outerjoin(sold, sold.c.product_id == Product.id).order_by(func.coalesce(sold.c.n, 0).desc(), Product.id.desc())
    else: stmt = stmt.order_by(Product.id.desc())
    stmt = stmt.options(selectinload(Product.images), selectinload(Product.sizes), selectinload(Product.colors))
    items = db.scalars(stmt.offset((page - 1) * page_size).limit(page_size)).all()
    return ProductPage(items=items, total=total, page=page, pages=max(1, math.ceil(total / page_size)))

def filters(q: str | None = Query(None, max_length=100), category: str | None = None,
            brand_id: int | None = None, min_price: float | None = Query(None, ge=0),
            max_price: float | None = Query(None, ge=0), size: str | None = None,
            color: str | None = None, featured: bool | None = None,
            sort: Literal["latest", "price_asc", "price_desc", "popular"] = "latest",
            page: int = Query(1, ge=1), page_size: int = Query(12, ge=1, le=60)):
    return (q, category, brand_id, min_price, max_price, size, color, featured, sort, page, page_size)

@router.get("/products", response_model=ProductPage)
def list_products(f=Depends(filters), db: Session = Depends(get_db)):
    return search_products(db, True, *f)

@router.get("/products/{slug}", response_model=ProductOut)
def product_detail(slug: str, db: Session = Depends(get_db)):
    p = db.scalar(select(Product).where(Product.slug == slug, Product.is_active.is_(True)))
    if not p: raise HTTPException(404, "Product not found")
    return p

@admin.get("/products", response_model=ProductPage)
def admin_list_products(f=Depends(filters), db: Session = Depends(get_db)):
    return search_products(db, False, *f)

def check_refs(db, category_id, brand_id):
    if category_id is not None: get_or_404(db, Category, category_id, "Category")
    if brand_id is not None: get_or_404(db, Brand, brand_id, "Brand")

@admin.post("/products", response_model=ProductOut, status_code=201)
def create_product(data: ProductIn, db: Session = Depends(get_db)):
    check_refs(db, data.category_id, data.brand_id)
    p = Product(**data.model_dump(exclude={"sizes", "colors"}), slug=unique_slug(db, Product, data.name))
    p.sizes = [ProductSize(**s.model_dump()) for s in data.sizes]
    p.colors = [ProductColor(**c.model_dump()) for c in data.colors]
    db.add(p); db.commit(); db.refresh(p)
    return p

@admin.put("/products/{id}", response_model=ProductOut)
def update_product(id: int, data: ProductUpdate, db: Session = Depends(get_db)):
    p = get_or_404(db, Product, id, "Product")
    d = data.model_dump(exclude_unset=True)
    check_refs(db, d.get("category_id"), d.get("brand_id"))
    sizes, colors = d.pop("sizes", None), d.pop("colors", None)
    for k, v in d.items(): setattr(p, k, v)
    if p.discount_price is not None and p.discount_price >= p.price:
        raise HTTPException(422, "discount_price must be lower than price")
    if "name" in d: p.slug = unique_slug(db, Product, p.name, id)
    if sizes is not None: p.sizes = [ProductSize(**s) for s in sizes]
    if colors is not None: p.colors = [ProductColor(**c) for c in colors]
    db.commit(); db.refresh(p)
    return p

@admin.delete("/products/{id}", status_code=204)
def delete_product(id: int, db: Session = Depends(get_db)):
    p = get_or_404(db, Product, id, "Product")
    if db.scalar(select(OrderItem.id).where(OrderItem.product_id == id)):
        raise HTTPException(409, "Product has order history; deactivate it instead (is_active=false)")
    db.delete(p); db.commit()

@admin.post("/products/{id}/images", response_model=list[ImageOut], status_code=201)
def upload_images(id: int, files: list[UploadFile] = File(...), db: Session = Depends(get_db)):
    p = get_or_404(db, Product, id, "Product")
    if len(p.images) + len(files) > 10:
        raise HTTPException(400, "Maximum 10 images per product")
    urls = [save_image(f) for f in files]
    for u in urls:
        p.images.append(ProductImage(url=u, is_primary=not p.images))
    db.commit(); db.refresh(p)
    return p.images

@admin.delete("/products/{id}/images/{image_id}", status_code=204)
def delete_image(id: int, image_id: int, db: Session = Depends(get_db)):
    img = db.get(ProductImage, image_id)
    if not img or img.product_id != id: raise HTTPException(404, "Image not found")
    was_primary = img.is_primary
    db.delete(img); db.flush()
    if was_primary:
        nxt = db.scalar(select(ProductImage).where(ProductImage.product_id == id).limit(1))
        if nxt: nxt.is_primary = True
    db.commit()

router.include_router(admin)
