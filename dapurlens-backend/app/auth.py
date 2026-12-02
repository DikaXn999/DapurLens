from datetime import datetime, timedelta, timezone

import bcrypt
import jwt

# Import database terlebih dahulu agar .env dimuat sebelum
# konfigurasi Gateway membaca SECRET_KEY.
from .database import get_db as _get_db

from .gateway.config import (
    SECRET_KEY,
    ALGORITHM,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)
from .gateway.dependencies import (
    oauth2_scheme,
    oauth2_scheme_optional,
    get_user_from_token,
    get_current_user,
    get_optional_user,
    require_role,
)


def hash_password(plain_password: str) -> str:
    """Mengubah password menjadi hash menggunakan bcrypt."""

    hashed = bcrypt.hashpw(
        plain_password.encode("utf-8"),
        bcrypt.gensalt(),
    )

    return hashed.decode("utf-8")


def verify_password(
    plain_password: str,
    hashed_password: str,
) -> bool:
    """Memeriksa kecocokan password dengan hash."""

    return bcrypt.checkpw(
        plain_password.encode("utf-8"),
        hashed_password.encode("utf-8"),
    )


def create_access_token(user_id: int) -> str:
    """Membuat JWT untuk pengguna yang berhasil login."""

    expire = datetime.now(timezone.utc) + timedelta(
        minutes=ACCESS_TOKEN_EXPIRE_MINUTES
    )

    payload = {
        "sub": str(user_id),
        "exp": expire,
    }

    return jwt.encode(
        payload,
        SECRET_KEY,
        algorithm=ALGORITHM,
    )


# Compatibility aliases untuk import lama dari app.auth.
_user_from_token = get_user_from_token

# Nama-nama yang sengaja diekspor ulang untuk kode/tes lama.
__all__ = [
    "_get_db",
    "_user_from_token",
    "ACCESS_TOKEN_EXPIRE_MINUTES",
    "ALGORITHM",
    "SECRET_KEY",
    "create_access_token",
    "get_current_user",
    "get_optional_user",
    "get_user_from_token",
    "hash_password",
    "oauth2_scheme",
    "oauth2_scheme_optional",
    "require_role",
    "verify_password",
]
