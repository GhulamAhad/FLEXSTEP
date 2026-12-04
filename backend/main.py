import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import select
from database.db import Base, engine, SessionLocal
import models
from models import User
from auth.security import hash_password
import os
from fastapi.staticfiles import StaticFiles
from routes import auth as auth_routes, catalog as catalog_routes, shop as shop_routes, admin_extra, account as account_routes
from utils import config

logging.basicConfig(filename="app_errors.log", level=logging.ERROR)

@asynccontextmanager
async def lifespan(app: FastAPI):
    if config.ENV == "production" and (len(config.JWT_SECRET) < 32 or config.JWT_SECRET.startswith("change-me") or config.ADMIN_PASSWORD == "ChangeMe123!"):
        raise RuntimeError("Refusing to start in production with default secrets: set a long JWT_SECRET and a new ADMIN_PASSWORD")
    Base.metadata.create_all(engine)
    with SessionLocal() as db:  # seed first admin from .env
        if not db.scalar(select(User).where(User.role == "admin")):
            db.add(User(full_name="FlexStep Admin", email=config.ADMIN_EMAIL.lower(),
                        password_hash=hash_password(config.ADMIN_PASSWORD), role="admin"))
            db.commit()
    yield

prod = config.ENV == "production"
app = FastAPI(title="FlexStep API", version="1.0.0", lifespan=lifespan,
              docs_url=None if prod else "/docs", redoc_url=None, openapi_url=None if prod else "/openapi.json")
app.add_middleware(CORSMiddleware, allow_origins=config.CORS_ORIGINS,
                   allow_credentials=True, allow_methods=["*"], allow_headers=["*"])
app.include_router(auth_routes.router)
app.include_router(catalog_routes.router)
app.include_router(shop_routes.router)
app.include_router(admin_extra.router)
app.include_router(account_routes.router)
os.makedirs(config.UPLOAD_DIR, exist_ok=True)
app.mount("/uploads", StaticFiles(directory=config.UPLOAD_DIR), name="uploads")

@app.get("/api/health")
def health():
    return {"status": "ok"}
