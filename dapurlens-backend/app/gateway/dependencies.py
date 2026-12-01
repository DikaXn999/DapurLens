from typing import Optional

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import User
from .config import ALGORITHM, SECRET_KEY


oauth2_scheme = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login"
)

oauth2_scheme_optional = OAuth2PasswordBearer(
    tokenUrl="/api/auth/login",
    auto_error=False,
)


def get_user_from_token(token: str, db: Session) -> User:
    """Decode JWT dan ambil pengguna yang sesuai dari database."""

    credentials_error = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Token tidak valid atau sudah kedaluwarsa",
        headers={"WWW-Authenticate": "Bearer"},
    )

    try:
        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM],
        )

        user_id = payload.get("sub")

        if user_id is None:
            raise credentials_error

    except jwt.PyJWTError:
        raise credentials_error

    user = db.query(User).filter(User.id == int(user_id)).first()

    if user is None or not user.is_active:
        raise credentials_error

    return user


def get_current_user(
    token: str = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Dependency untuk endpoint yang wajib login."""

    return get_user_from_token(token, db)


def require_role(*allowed_roles: str):
    """Dependency untuk membatasi akses berdasarkan role."""

    def role_checker(
        current_user: User = Depends(get_current_user),
    ) -> User:
        if current_user.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Anda tidak memiliki izin untuk mengakses fitur ini",
            )

        return current_user

    return role_checker


def get_optional_user(
    token: Optional[str] = Depends(oauth2_scheme_optional),
    db: Session = Depends(get_db),
) -> Optional[User]:
    """Dependency untuk endpoint yang boleh diakses guest maupun user login."""

    if not token:
        return None

    return get_user_from_token(token, db)
