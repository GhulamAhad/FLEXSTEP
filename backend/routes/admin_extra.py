from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from pydantic import BaseModel
from sqlalchemy import func, select
from sqlalchemy.orm import Session
from database.db import get_db
from models import Order, User
from auth.security import admin_only
from services.uploads import save_image

router = APIRouter(prefix="/api/admin", tags=["Admin Extra"], dependencies=[Depends(admin_only)])

@router.post("/upload", status_code=201)
def upload(file: UploadFile = File(...)):
    return {"url": save_image(file)}

@router.get("/customers")
def customers(db: Session = Depends(get_db)):
    agg = (select(Order.user_id, func.count().label("n"), func.sum(Order.total).label("spent"))
           .where(Order.status != "cancelled").group_by(Order.user_id).subquery())
    rows = db.execute(select(User, agg.c.n, agg.c.spent).outerjoin(agg, agg.c.user_id == User.id)
                      .where(User.role == "customer").order_by(User.id.desc())).all()
    return [{"id": u.id, "full_name": u.full_name, "email": u.email, "phone": u.phone, "is_active": u.is_active,
             "joined": u.created_at, "orders": n or 0, "spent": float(s or 0)} for u, n, s in rows]

class ActiveIn(BaseModel):
    is_active: bool

@router.put("/customers/{id}/active")
def set_active(id: int, d: ActiveIn, db: Session = Depends(get_db)):
    u = db.get(User, id)
    if not u or u.role != "customer": raise HTTPException(404, "Customer not found")
    u.is_active = d.is_active; db.commit()
    return {"id": u.id, "is_active": u.is_active}

# ---------- Analytics ----------
from datetime import datetime, timedelta
from typing import Literal
from models import OrderItem

@router.get("/analytics")
def analytics(period: Literal["daily", "weekly", "monthly"] = "daily", db: Session = Depends(get_db)):
    today = datetime.utcnow().date()
    since = today - timedelta(days={"daily": 29, "weekly": 83, "monthly": 364}[period])
    def key(d):
        if period == "daily": return d.isoformat()
        if period == "weekly": return (d - timedelta(days=d.weekday())).isoformat()
        return d.strftime("%Y-%m")
    buckets, d = {}, since
    while d <= today:
        buckets.setdefault(key(d), {"label": key(d), "revenue": 0.0, "orders": 0}); d += timedelta(days=1)
    rows = db.execute(select(Order.created_at, Order.total).where(Order.status != "cancelled",
                      Order.created_at >= datetime.combine(since, datetime.min.time()))).all()
    for ts, total in rows:
        b = buckets.get(key(ts.date()))
        if b: b["revenue"] += float(total); b["orders"] += 1
    top = db.execute(select(OrderItem.product_name, func.sum(OrderItem.quantity), func.sum(OrderItem.unit_price * OrderItem.quantity))
                     .join(Order, Order.id == OrderItem.order_id).where(Order.status != "cancelled")
                     .group_by(OrderItem.product_id, OrderItem.product_name).order_by(func.sum(OrderItem.quantity).desc()).limit(5)).all()
    return {"period": period, "series": list(buckets.values()),
            "top_products": [{"name": n, "units": int(q), "revenue": float(r)} for n, q, r in top]}
