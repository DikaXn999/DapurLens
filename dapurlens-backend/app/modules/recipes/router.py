from typing import Optional

from fastapi import APIRouter, Depends, Query, Response, status
from sqlalchemy.orm import Session

from ...database import get_db
from ...gateway.dependencies import require_role
from ...models import User
from . import service
from .schemas import FoodCreate, FoodOut, FoodUpdate


router = APIRouter(prefix="/api/foods", tags=["Recipes"])


@router.get("", response_model=list[FoodOut])
def list_foods(
    db: Session = Depends(get_db),
    tag: Optional[str] = Query(None, description="Filter: 'viral' atau 'daerah'"),
    q: Optional[str] = Query(None, description="Kata kunci pencarian nama/daerah"),
):
    return service.list_foods(db, tag=tag, q=q)


@router.get("/{slug}", response_model=FoodOut)
def get_food(slug: str, db: Session = Depends(get_db)):
    return service.get_food(db, slug)


@router.post("", response_model=FoodOut, status_code=status.HTTP_201_CREATED)
def create_food(
    payload: FoodCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("PENGGUNA", "KREATOR", "ADMIN")),
):
    return service.create_food(db, payload, user=current_user, owner_id=current_user.id)


@router.patch("/{slug}", response_model=FoodOut)
def update_food(
    slug: str,
    payload: FoodUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("PENGGUNA", "KREATOR", "ADMIN")),
):
    return service.update_food(db, slug, payload, current_user)


@router.delete("/{slug}", status_code=status.HTTP_204_NO_CONTENT)
def delete_food(
    slug: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("PENGGUNA", "KREATOR", "ADMIN")),
):
    service.delete_food(db, slug, current_user)
    return Response(status_code=status.HTTP_204_NO_CONTENT)
