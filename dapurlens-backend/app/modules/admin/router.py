from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ...database import get_db
from ...gateway.dependencies import require_role
from ...models import User
from . import service
from .schemas import AdminUserOut, UserStatusUpdate


router = APIRouter(
    prefix="/api/admin",
    tags=["Admin"],
)


@router.get(
    "/users",
    response_model=list[AdminUserOut],
)
def get_users(
    limit: int = Query(50, ge=1, le=100),
    offset: int = Query(0, ge=0),
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("ADMIN")),
):
    """Menampilkan daftar akun khusus Admin."""

    return service.list_users(
        db=db,
        limit=limit,
        offset=offset,
    )


@router.patch(
    "/users/{user_id}/status",
    response_model=AdminUserOut,
)
def change_user_status(
    user_id: int,
    payload: UserStatusUpdate,
    db: Session = Depends(get_db),
    admin: User = Depends(require_role("ADMIN")),
):
    """Mengaktifkan atau menangguhkan akun pengguna."""

    return service.update_user_status(
        db=db,
        user_id=user_id,
        payload=payload,
        admin=admin,
    )
