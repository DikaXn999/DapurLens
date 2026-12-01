
from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ...auth import (
    create_access_token,
    hash_password,
    verify_password,
)
from ...models import User
from .schemas import UserCreate, UserLogin, TokenOut, UserOut


def register_user(db: Session, payload: UserCreate) -> TokenOut:
    existing = db.query(User).filter(User.email == payload.email).first()

    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="Email sudah terdaftar",
        )

    user = User(
        email=payload.email,
        name=payload.name,
        hashed_password=hash_password(payload.password),
    )

    db.add(user)
    db.commit()
    db.refresh(user)

    token = create_access_token(user_id=user.id)

    return TokenOut(
        access_token=token,
        user=UserOut.model_validate(user),
    )


def login_user(db: Session, payload: UserLogin) -> TokenOut:
    user = db.query(User).filter(User.email == payload.email).first()

    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Email atau password salah",
    )

    if not user or not verify_password(
        payload.password,
        user.hashed_password,
    ):
        raise invalid_credentials

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Akun ditangguhkan. Silakan hubungi administrator.",
        )

    token = create_access_token(user_id=user.id)

    return TokenOut(
        access_token=token,
        user=UserOut.model_validate(user),
    )
