from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session
from database.db import get_db
from models import User
from schemas.auth import RegisterIn, TokenOut, UserOut
from utils.ratelimit import limit
from auth.security import hash_password, verify_password, create_token, current_user

router = APIRouter(prefix="/api/auth", tags=["Authentication"])

@router.post("/register", response_model=TokenOut, status_code=201, dependencies=[Depends(limit(10, 60, "register"))])
def register(data: RegisterIn, db: Session = Depends(get_db)):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(409, "Email already registered")
    user = User(full_name=data.full_name, email=email, phone=data.phone,
                password_hash=hash_password(data.password), role="customer")  # role never client-controlled
    db.add(user); db.commit(); db.refresh(user)
    return TokenOut(access_token=create_token(user), user=user)

@router.post("/login", response_model=TokenOut, dependencies=[Depends(limit(10, 60, "login"))])
def login(form: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == form.username.lower()))
    if not user or not verify_password(form.password, user.password_hash) or not user.is_active:
        raise HTTPException(401, "Incorrect email or password")
    return TokenOut(access_token=create_token(user), user=user)

@router.get("/me", response_model=UserOut)
def me(user: User = Depends(current_user)):
    return user
