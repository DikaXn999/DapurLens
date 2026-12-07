from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...database import get_db
from ...gateway.dependencies import require_role
from ...models import User
from . import service
from .schemas import CreatorStatsOut


router = APIRouter(prefix="/api/creators", tags=["Creators"])


@router.get("/me/stats", response_model=CreatorStatsOut)
def get_my_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("KREATOR")),
):
    return service.get_creator_stats(db, current_user)
