from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from ...models import User
from .schemas import UserStatusUpdate


def list_users(
    db: Session,
    limit: int = 50,
    offset: int = 0,
):
    return (
        db.query(User)
        .order_by(User.id.asc())
        .offset(offset)
        .limit(limit)
        .all()
    )


def update_user_status(
    db: Session,
    user_id: int,
    payload: UserStatusUpdate,
    admin: User,
):
    if user_id == admin.id and not payload.is_active:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Admin tidak dapat menangguhkan akun sendiri",
        )

    user = db.query(User).filter(User.id == user_id).first()

    if user is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Pengguna tidak ditemukan",
        )

    user.is_active = payload.is_active

    db.commit()
    db.refresh(user)

    return user
