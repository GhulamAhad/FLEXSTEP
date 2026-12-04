from datetime import datetime
from decimal import Decimal as D
from typing import Literal
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException, Query
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session, selectinload
from database.db import get_db
from models import (Banner, Cart, CartItem, Coupon, Notification, Order, OrderItem,
                    Payment, Product, ProductSize, User, Wishlist)
from schemas.catalog import ProductOut
from auth.security import admin_only, current_user
from utils import config
from services.email import send_email
from services.notify import order_email_text, send_whatsapp

router = APIRouter(prefix="/api", tags=["Shop"])
admin = APIRouter(prefix="/admin", tags=["Admin Shop"], dependencies=[Depends(admin_only)])

def price_of(p): return p.discount_price or p.price   # server-side price, never from client

# ---------------- Cart ----------------
def get_cart(db, user):
    c = db.scalar(select(Cart).where(Cart.user_id == user.id))
    if not c:
        c = Cart(user_id=user.id); db.add(c); db.flush()
    return c

def cart_view(db, cart):
    items, sub = [], D(0)
    for it in cart.items:
        p = db.get(Product, it.product_id); pr = price_of(p); sub += pr * it.quantity
        items.append({"id": it.id, "product_id": p.id, "name": p.name, "slug": p.slug,
                      "image": next((i.url for i in p.images if i.is_primary), None),
                      "size": it.size, "color": it.color, "quantity": it.quantity,
                      "unit_price": float(pr), "line_total": float(pr * it.quantity)})
    return {"items": items, "subtotal": float(sub)}

class CartIn(BaseModel):
    product_id: int
    size: str
    color: str
    quantity: int = Field(1, ge=1, le=10)

@router.get("/cart")
def view_cart(user: User = Depends(current_user), db: Session = Depends(get_db)):
    c = get_cart(db, user); db.commit()
    return cart_view(db, c)

@router.post("/cart/items")
def add_to_cart(d: CartIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    p = db.get(Product, d.product_id)
    if not p or not p.is_active: raise HTTPException(404, "Product not found")
    sz = next((s for s in p.sizes if s.size == d.size), None)
    if not sz: raise HTTPException(400, "Size not available")
    col = next((c.name for c in p.colors if c.name.lower() == d.color.lower()), None)
    if p.colors and not col: raise HTTPException(400, "Color not available")
    col = col or d.color
    cart = get_cart(db, user)
    it = next((i for i in cart.items if (i.product_id, i.size, i.color) == (p.id, d.size, col)), None)
    qty = (it.quantity if it else 0) + d.quantity
    if qty > sz.stock: raise HTTPException(409, f"Only {sz.stock} left in size {d.size}")
    if it: it.quantity = qty
    else: cart.items.append(CartItem(product_id=p.id, size=d.size, color=col, quantity=d.quantity))
    db.commit(); db.refresh(cart)
    return cart_view(db, cart)

class QtyIn(BaseModel):
    quantity: int = Field(ge=1, le=10)

def own_item(db, user, item_id):
    it = db.get(CartItem, item_id); cart = get_cart(db, user)
    if not it or it.cart_id != cart.id: raise HTTPException(404, "Cart item not found")
    return cart, it

@router.put("/cart/items/{item_id}")
def update_cart_item(item_id: int, d: QtyIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    cart, it = own_item(db, user, item_id)
    sz = db.scalar(select(ProductSize).where(ProductSize.product_id == it.product_id, ProductSize.size == it.size))
    if not sz or d.quantity > sz.stock: raise HTTPException(409, f"Only {sz.stock if sz else 0} in stock")
    it.quantity = d.quantity; db.commit(); db.refresh(cart)
    return cart_view(db, cart)

@router.delete("/cart/items/{item_id}")
def remove_cart_item(item_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    cart, it = own_item(db, user, item_id)
    db.delete(it); db.commit(); db.refresh(cart)
    return cart_view(db, cart)

# ---------------- Wishlist ----------------
@router.get("/wishlist", response_model=list[ProductOut])
def get_wishlist(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Product).join(Wishlist, Wishlist.product_id == Product.id)
                      .where(Wishlist.user_id == user.id, Product.is_active.is_(True))).all()

@router.post("/wishlist/{product_id}", status_code=201)
def add_wish(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Product, product_id): raise HTTPException(404, "Product not found")
    if not db.scalar(select(Wishlist.id).where(Wishlist.user_id == user.id, Wishlist.product_id == product_id)):
        db.add(Wishlist(user_id=user.id, product_id=product_id)); db.commit()
    return {"ok": True}

@router.delete("/wishlist/{product_id}", status_code=204)
def remove_wish(product_id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    w = db.scalar(select(Wishlist).where(Wishlist.user_id == user.id, Wishlist.product_id == product_id))
    if w: db.delete(w); db.commit()

# ---------------- Coupons ----------------
def check_coupon(db, code, subtotal):
    c = db.scalar(select(Coupon).where(Coupon.code == code.strip().upper()))
    if not c or not c.is_active: raise HTTPException(400, "Invalid coupon")
    if c.expires_at and c.expires_at < datetime.utcnow(): raise HTTPException(400, "Coupon has expired")
    if c.usage_limit is not None and c.used_count >= c.usage_limit: raise HTTPException(400, "Coupon usage limit reached")
    if subtotal < c.min_order: raise HTTPException(400, f"Minimum order of Rs. {c.min_order} required")
    disc = subtotal * c.value / 100 if c.discount_type == "percent" else c.value
    return c, min(D(disc).quantize(D("0.01")), subtotal)

class CouponCheck(BaseModel):
    code: str

@router.post("/coupons/validate")
def validate_coupon(d: CouponCheck, user: User = Depends(current_user), db: Session = Depends(get_db)):
    sub = D(str(cart_view(db, get_cart(db, user))["subtotal"]))
    c, disc = check_coupon(db, d.code, sub)
    return {"code": c.code, "discount": float(disc)}

class CouponIn(BaseModel):
    code: str = Field(min_length=3, max_length=40)
    discount_type: Literal["percent", "fixed"]
    value: float = Field(gt=0)
    min_order: float = Field(default=0, ge=0)
    expires_at: datetime | None = None
    usage_limit: int | None = Field(default=None, ge=1)

    @model_validator(mode="after")
    def pct(self):
        if self.discount_type == "percent" and self.value > 100: raise ValueError("percent must be <= 100")
        return self

@admin.post("/coupons", status_code=201)
def create_coupon(d: CouponIn, db: Session = Depends(get_db)):
    code = d.code.strip().upper()
    if db.scalar(select(Coupon.id).where(Coupon.code == code)): raise HTTPException(409, "Coupon code exists")
    c = Coupon(**d.model_dump(exclude={"code"}), code=code); db.add(c); db.commit(); db.refresh(c)
    return {"id": c.id, "code": c.code}

@admin.get("/coupons")
def list_coupons(db: Session = Depends(get_db)):
    return [{"id": c.id, "code": c.code, "type": c.discount_type, "value": float(c.value), "used": c.used_count,
             "limit": c.usage_limit, "expires_at": c.expires_at, "active": c.is_active}
            for c in db.scalars(select(Coupon).order_by(Coupon.id.desc()))]

@admin.delete("/coupons/{id}", status_code=204)
def deactivate_coupon(id: int, db: Session = Depends(get_db)):
    c = db.get(Coupon, id)
    if not c: raise HTTPException(404, "Coupon not found")
    c.is_active = False; db.commit()

# ---------------- Orders ----------------
class CheckoutIn(BaseModel):
    ship_name: str = Field(min_length=2, max_length=120)
    ship_phone: str = Field(min_length=7, max_length=30)
    ship_address: str = Field(min_length=5, max_length=400)
    ship_city: str = Field(min_length=2, max_length=80)
    payment_method: Literal["cod", "jazzcash", "easypaisa", "card"] = "cod"
    coupon_code: str | None = None

def order_out(o):
    f = float
    return {"id": o.id, "status": o.status, "created_at": o.created_at, "tracking_number": o.tracking_number,
            "subtotal": f(o.subtotal), "shipping": f(o.shipping), "discount": f(o.discount), "total": f(o.total),
            "ship_name": o.ship_name, "ship_phone": o.ship_phone, "ship_address": o.ship_address, "ship_city": o.ship_city,
            "payment": {"method": o.payment.method, "status": o.payment.status} if o.payment else None,
            "items": [{"product_id": i.product_id, "product_name": i.product_name, "size": i.size, "color": i.color,
                       "unit_price": f(i.unit_price), "quantity": i.quantity} for i in o.items]}

def notify(db, user_id, title, msg): db.add(Notification(user_id=user_id, title=title, message=msg))

@router.post("/orders", status_code=201)
def place_order(d: CheckoutIn, bg: BackgroundTasks, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if d.payment_method != "cod":
        raise HTTPException(501, f"{d.payment_method} gateway is not configured yet; use cod")
    cart = get_cart(db, user)
    if not cart.items: raise HTTPException(400, "Cart is empty")
    sub, lines, touched = D(0), [], []
    for it in cart.items:
        p = db.get(Product, it.product_id)
        sz = db.scalar(select(ProductSize).where(ProductSize.product_id == it.product_id, ProductSize.size == it.size))
        if not p or not p.is_active or not sz: raise HTTPException(409, "An item in your cart is no longer available")
        # atomic stock decrement: fails instead of overselling under concurrent orders
        r = db.execute(update(ProductSize).where(ProductSize.id == sz.id, ProductSize.stock >= it.quantity)
                       .values(stock=ProductSize.stock - it.quantity))
        if r.rowcount != 1: raise HTTPException(409, f"{p.name} (size {it.size}) is out of stock")
        touched.append((p, sz)); pr = price_of(p); sub += pr * it.quantity
        lines.append(OrderItem(product_id=p.id, product_name=p.name, size=it.size, color=it.color,
                               unit_price=pr, quantity=it.quantity))
    coupon, disc = None, D(0)
    if d.coupon_code:
        coupon, disc = check_coupon(db, d.coupon_code, sub)
        r = db.execute(update(Coupon).where(Coupon.id == coupon.id,
                       or_(Coupon.usage_limit.is_(None), Coupon.used_count < Coupon.usage_limit))
                       .values(used_count=Coupon.used_count + 1))
        if r.rowcount != 1: raise HTTPException(400, "Coupon usage limit reached")
    ship = D(0) if sub >= config.FREE_SHIPPING_OVER else config.SHIPPING_FLAT
    total = sub - disc + ship
    o = Order(user_id=user.id, subtotal=sub, shipping=ship, discount=disc, total=total,
              coupon_id=coupon.id if coupon else None, **d.model_dump(include={"ship_name", "ship_phone", "ship_address", "ship_city"}))
    o.items = lines; o.payment = Payment(method="cod", amount=total)
    db.add(o); cart.items.clear(); db.flush()
    notify(db, user.id, "Order placed", f"Your order #{o.id} (Rs. {total}) was received.")
    notify(db, None, "New order", f"Order #{o.id} from {user.full_name}, Rs. {total}")
    for p, sz in touched:
        db.refresh(sz)
        if sz.stock <= config.LOW_STOCK_LIMIT:
            notify(db, None, "Low stock", f"{p.name} size {sz.size}: {sz.stock} left")
    db.commit(); db.refresh(o)
    out = order_out(o)
    bg.add_task(send_email, user.email, f"Your FlexStep order #{o.id} is confirmed", order_email_text(user.full_name, out))
    bg.add_task(send_whatsapp, config.WHATSAPP_ADMIN_TO, f"New FlexStep order #{o.id}: Rs. {out['total']:,.0f} from {user.full_name} ({o.ship_phone}), {o.ship_city}")
    return out

@router.get("/orders")
def my_orders(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [order_out(o) for o in db.scalars(select(Order).where(Order.user_id == user.id).order_by(Order.id.desc()))]

def my_order(db, user, id):
    o = db.get(Order, id)
    if not o or (o.user_id != user.id and user.role != "admin"): raise HTTPException(404, "Order not found")
    return o

@router.get("/orders/{id}")
def order_detail(id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    return order_out(my_order(db, user, id))

def restore_stock(db, o):
    for i in o.items:
        db.execute(update(ProductSize).where(ProductSize.product_id == i.product_id, ProductSize.size == i.size)
                   .values(stock=ProductSize.stock + i.quantity))
    if o.coupon_id:
        db.execute(update(Coupon).where(Coupon.id == o.coupon_id, Coupon.used_count > 0).values(used_count=Coupon.used_count - 1))
    if o.payment and o.payment.status == "paid": o.payment.status = "refunded"

@router.post("/orders/{id}/cancel")
def cancel_order(id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    o = my_order(db, user, id)
    if o.user_id != user.id or o.status != "pending":
        raise HTTPException(409, "Only your pending orders can be cancelled")
    o.status = "cancelled"; restore_stock(db, o); db.commit(); db.refresh(o)
    return order_out(o)

@router.get("/notifications")
def my_notifications(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return [{"id": n.id, "title": n.title, "message": n.message, "is_read": n.is_read, "created_at": n.created_at}
            for n in db.scalars(select(Notification).where(Notification.user_id == user.id).order_by(Notification.id.desc()).limit(50))]

# ---------------- Admin: orders, stats, banners ----------------
FLOW = {"pending": {"confirmed", "cancelled"}, "confirmed": {"processing", "cancelled"},
        "processing": {"shipped", "cancelled"}, "shipped": {"delivered"}, "delivered": set(), "cancelled": set()}

class StatusIn(BaseModel):
    status: Literal["confirmed", "processing", "shipped", "delivered", "cancelled"]
    tracking_number: str | None = Field(default=None, max_length=80)

@admin.get("/orders")
def admin_orders(status: str | None = None, page: int = Query(1, ge=1), page_size: int = Query(20, ge=1, le=100),
                 db: Session = Depends(get_db)):
    stmt = select(Order)
    if status: stmt = stmt.where(Order.status == status)
    total = db.scalar(select(func.count()).select_from(stmt.subquery()))
    rows = db.scalars(stmt.order_by(Order.id.desc()).offset((page - 1) * page_size).limit(page_size)
                      .options(selectinload(Order.items), selectinload(Order.payment))).all()
    return {"items": [order_out(o) for o in rows], "total": total, "page": page}

@admin.put("/orders/{id}/status")
def set_status(id: int, d: StatusIn, db: Session = Depends(get_db)):
    o = db.get(Order, id)
    if not o: raise HTTPException(404, "Order not found")
    if d.status not in FLOW[o.status]:
        raise HTTPException(409, f"Cannot move order from {o.status} to {d.status}")
    if d.status == "cancelled": restore_stock(db, o)
    if d.status == "shipped" and d.tracking_number: o.tracking_number = d.tracking_number
    if d.status == "delivered" and o.payment and o.payment.method == "cod": o.payment.status = "paid"
    o.status = d.status
    notify(db, o.user_id, f"Order {d.status}", f"Your order #{o.id} is now {d.status}.")
    db.commit(); db.refresh(o)
    return order_out(o)

@admin.get("/stats")
def stats(db: Session = Depends(get_db)):
    n = lambda s: db.scalar(s) or 0
    cnt = lambda st=None: n(select(func.count()).select_from(Order).where(Order.status == st) if st else select(func.count(Order.id)))
    low = db.execute(select(Product.name, ProductSize.size, ProductSize.stock).join(Product)
                     .where(ProductSize.stock <= config.LOW_STOCK_LIMIT, Product.is_active.is_(True)).limit(50)).all()
    daily = db.execute(select(func.date(Order.created_at), func.sum(Order.total), func.count())
                       .where(Order.status != "cancelled").group_by(func.date(Order.created_at))
                       .order_by(func.date(Order.created_at).desc()).limit(30)).all()
    return {"revenue": float(n(select(func.sum(Order.total)).where(Order.status == "delivered"))),
            "orders": cnt(), "pending_orders": cnt("pending"), "delivered_orders": cnt("delivered"),
            "customers": n(select(func.count(User.id)).where(User.role == "customer")),
            "products": n(select(func.count(Product.id))),
            "low_stock": [{"product": a, "size": b, "stock": c} for a, b, c in low],
            "daily_sales": [{"date": str(a), "revenue": float(b), "orders": c} for a, b, c in daily]}

@admin.get("/notifications")
def admin_notifications(db: Session = Depends(get_db)):
    return [{"id": n.id, "title": n.title, "message": n.message, "created_at": n.created_at}
            for n in db.scalars(select(Notification).where(Notification.user_id.is_(None)).order_by(Notification.id.desc()).limit(50))]

class BannerIn(BaseModel):
    title: str = Field(max_length=150)
    subtitle: str | None = Field(default=None, max_length=250)
    image_url: str = Field(max_length=500)
    link_url: str | None = Field(default=None, max_length=300)
    position: int = 0

@router.get("/banners")
def banners(db: Session = Depends(get_db)):
    return [{"id": b.id, "title": b.title, "subtitle": b.subtitle, "image_url": b.image_url, "link_url": b.link_url}
            for b in db.scalars(select(Banner).where(Banner.is_active.is_(True)).order_by(Banner.position))]

@admin.post("/banners", status_code=201)
def create_banner(d: BannerIn, db: Session = Depends(get_db)):
    b = Banner(**d.model_dump()); db.add(b); db.commit()
    return {"id": b.id}

@admin.delete("/banners/{id}", status_code=204)
def delete_banner(id: int, db: Session = Depends(get_db)):
    b = db.get(Banner, id)
    if b: db.delete(b); db.commit()

router.include_router(admin)

@router.get("/shipping")
def shipping_rules():
    return {"flat": float(config.SHIPPING_FLAT), "free_over": float(config.FREE_SHIPPING_OVER)}
