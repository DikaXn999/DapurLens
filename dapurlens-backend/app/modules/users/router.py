from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database import get_db
from ...gateway.dependencies import get_current_user
from ...models import User
from . import service
from .schemas import UserCreate, UserLogin, UserOut, TokenOut


router = APIRouter(prefix="/api/auth", tags=["Users"])


@router.post(
    "/register",
    response_model=TokenOut,
    status_code=201,
)
def register(
    payload: UserCreate,
    db: Session = Depends(get_db),
):
    return service.register_user(db, payload)


@router.post("/login", response_model=TokenOut)
def login(
    payload: UserLogin,
    db: Session = Depends(get_db),
):
    return service.login_user(db, payload)


@router.get("/me", response_model=UserOut)
def get_me(
    current_user: User = Depends(get_current_user),
):
    return current_user
