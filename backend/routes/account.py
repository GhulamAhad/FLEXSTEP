from datetime import datetime, timedelta, timezone
import jwt
from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from database.db import get_db
from models import Address, Order, OrderItem, Product, Review, User
from schemas.auth import UserOut
from auth.security import admin_only, current_user, hash_password, verify_password
from services.email import send_email
from services.notify import wa_number
from utils.ratelimit import limit
from utils import config

router = APIRouter(prefix="/api", tags=["Account"])
admin = APIRouter(prefix="/admin", tags=["Admin Reviews"], dependencies=[Depends(admin_only)])

# ---------- Profile & password ----------
class ProfileIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str | None = Field(default=None, max_length=30)

@router.put("/auth/profile", response_model=UserOut)
def update_profile(d: ProfileIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    user.full_name, user.phone = d.full_name, d.phone
    db.commit(); db.refresh(user)
    return user

class ChangePw(BaseModel):
    current_password: str
    new_password: str = Field(min_length=8, max_length=72)

@router.post("/auth/change-password")
def change_password(d: ChangePw, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not verify_password(d.current_password, user.password_hash):
        raise HTTPException(400, "Current password is incorrect")
    user.password_hash = hash_password(d.new_password); db.commit()
    return {"message": "Password updated"}

class ForgotIn(BaseModel):
    email: EmailStr

@router.post("/auth/forgot-password", dependencies=[Depends(limit(5, 60, "forgot"))])
def forgot_password(d: ForgotIn, bg: BackgroundTasks, db: Session = Depends(get_db)):
    u = db.scalar(select(User).where(User.email == d.email.lower()))
    if u and u.is_active:
        exp = datetime.now(timezone.utc) + timedelta(minutes=30)
        # "pv" ties the token to the current password hash, so it works only once
        tok = jwt.encode({"sub": str(u.id), "purpose": "reset", "pv": u.password_hash[-10:], "exp": exp},
                         config.JWT_SECRET, algorithm=config.JWT_ALGORITHM)
        bg.add_task(send_email, u.email, "Reset your FlexStep password",
                    f"Hi {u.full_name},\n\nReset your password (link valid for 30 minutes):\n"
                    f"{config.FRONTEND_URL}/reset-password?token={tok}\n\nIf you didn't ask for this, ignore this email.")
    return {"message": "If that email is registered, a reset link has been sent."}   # same answer either way

class ResetIn(BaseModel):
    token: str
    new_password: str = Field(min_length=8, max_length=72)

@router.post("/auth/reset-password")
def reset_password(d: ResetIn, db: Session = Depends(get_db)):
    bad = HTTPException(400, "This reset link is invalid or has expired")
    try:
        data = jwt.decode(d.token, config.JWT_SECRET, algorithms=[config.JWT_ALGORITHM])
    except jwt.PyJWTError:
        raise bad
    u = db.get(User, int(data.get("sub", 0))) if data.get("purpose") == "reset" else None
    if not u or u.password_hash[-10:] != data.get("pv"): raise bad
    u.password_hash = hash_password(d.new_password); db.commit()
    return {"message": "Password updated. You can log in now."}

# ---------- Addresses ----------
class AddressIn(BaseModel):
    full_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=7, max_length=30)
    address_line: str = Field(min_length=5, max_length=300)
    city: str = Field(min_length=2, max_length=80)
    province: str | None = Field(default=None, max_length=80)
    postal_code: str | None = Field(default=None, max_length=15)
    is_default: bool = False

class AddressOut(AddressIn):
    id: int
    model_config = {"from_attributes": True}

def mine(db, user, id):
    a = db.get(Address, id)
    if not a or a.user_id != user.id: raise HTTPException(404, "Address not found")
    return a

def single_default(db, user, keep):
    for a in db.scalars(select(Address).where(Address.user_id == user.id, Address.id != keep.id)): a.is_default = False

@router.get("/addresses", response_model=list[AddressOut])
def list_addresses(user: User = Depends(current_user), db: Session = Depends(get_db)):
    return db.scalars(select(Address).where(Address.user_id == user.id).order_by(Address.is_default.desc(), Address.id)).all()

@router.post("/addresses", response_model=AddressOut, status_code=201)
def add_address(d: AddressIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    first = not db.scalar(select(Address.id).where(Address.user_id == user.id))
    a = Address(user_id=user.id, **{**d.model_dump(), "is_default": d.is_default or first})
    db.add(a); db.flush()
    if a.is_default: single_default(db, user, a)
    db.commit(); db.refresh(a)
    return a

@router.put("/addresses/{id}", response_model=AddressOut)
def edit_address(id: int, d: AddressIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    a = mine(db, user, id)
    for k, v in d.model_dump().items(): setattr(a, k, v)
    if a.is_default: single_default(db, user, a)
    db.commit(); db.refresh(a)
    return a

@router.delete("/addresses/{id}", status_code=204)
def delete_address(id: int, user: User = Depends(current_user), db: Session = Depends(get_db)):
    db.delete(mine(db, user, id)); db.commit()

# ---------- Reviews ----------
class ReviewIn(BaseModel):
    rating: int = Field(ge=1, le=5)
    comment: str | None = Field(default=None, max_length=1000)

@router.get("/products/{product_id}/reviews")
def product_reviews(product_id: int, db: Session = Depends(get_db)):
    rows = db.execute(select(Review, User.full_name).join(User, User.id == Review.user_id)
                      .where(Review.product_id == product_id, Review.is_approved.is_(True)).order_by(Review.id.desc())).all()
    avg = sum(r.rating for r, _ in rows) / len(rows) if rows else 0
    return {"average": round(avg, 1), "count": len(rows),
            "items": [{"id": r.id, "rating": r.rating, "comment": r.comment, "author": n.split()[0], "created_at": r.created_at} for r, n in rows]}

@router.post("/products/{product_id}/reviews", status_code=201)
def add_review(product_id: int, d: ReviewIn, user: User = Depends(current_user), db: Session = Depends(get_db)):
    if not db.get(Product, product_id): raise HTTPException(404, "Product not found")
    bought = db.scalar(select(OrderItem.id).join(Order, Order.id == OrderItem.order_id)
                       .where(Order.user_id == user.id, Order.status == "delivered", OrderItem.product_id == product_id).limit(1))
    if not bought: raise HTTPException(403, "Only customers who have received this product can review it")
    r = db.scalar(select(Review).where(Review.user_id == user.id, Review.product_id == product_id)) or Review(user_id=user.id, product_id=product_id)
    r.rating, r.comment, r.is_approved = d.rating, d.comment, False   # every new or edited review is moderated
    db.add(r); db.commit()
    return {"message": "Thanks! Your review will appear once it is approved."}

@admin.get("/reviews")
def admin_reviews(status: str = "pending", db: Session = Depends(get_db)):
    rows = db.execute(select(Review, User.full_name, Product.name).join(User, User.id == Review.user_id).join(Product, Product.id == Review.product_id)
                      .where(Review.is_approved.is_(status == "approved")).order_by(Review.id.desc()).limit(100)).all()
    return [{"id": r.id, "rating": r.rating, "comment": r.comment, "author": n, "product": p, "approved": r.is_approved} for r, n, p in rows]

@admin.put("/reviews/{id}/approve")
def approve_review(id: int, db: Session = Depends(get_db)):
    r = db.get(Review, id)
    if not r: raise HTTPException(404, "Review not found")
    r.is_approved = True; db.commit()
    return {"id": id, "approved": True}

@admin.delete("/reviews/{id}", status_code=204)
def delete_review(id: int, db: Session = Depends(get_db)):
    r = db.get(Review, id)
    if r: db.delete(r); db.commit()

router.include_router(admin)

@router.get("/store-info")
def store_info():
    return {"whatsapp": wa_number(config.STORE_WHATSAPP)}
