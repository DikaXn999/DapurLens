from typing import Optional

from fastapi import Depends, FastAPI, Header
from sqlalchemy.orm import Session

from .database import get_db
from .gateway.middleware import configure_gateway
from .guest_quota import (
    GUEST_SCAN_LIMIT,
    get_guest_remaining,
    validate_guest_id,
)
from .modules.media.router import router as media_router
from .modules.recipes.router import router as recipes_router
from .modules.users.router import router as users_router
from .modules.vision.router import detections_router
from .modules.vision.router import router as vision_router
from .modules.vision.router import guest_detections_router
from .modules.admin.router import router as admin_router
from .modules.creators.router import router as creators_router


app = FastAPI(title="DapurLens API")

# Centralized gateway configuration
configure_gateway(app)

# Register module routers
app.include_router(users_router)
app.include_router(recipes_router)
app.include_router(media_router)
app.include_router(vision_router)
app.include_router(detections_router)
app.include_router(guest_detections_router)
app.include_router(admin_router)
app.include_router(creators_router)


@app.get("/api/health")
def health_check():
    return {"status": "ok"}


@app.get("/api/guest/scan-quota")
def guest_scan_quota(
    x_guest_id: Optional[str] = Header(None),
    db: Session = Depends(get_db),
):
    guest_id = validate_guest_id(x_guest_id)

    return {
        "limit": GUEST_SCAN_LIMIT,
        "remaining": get_guest_remaining(db, guest_id),
    }
