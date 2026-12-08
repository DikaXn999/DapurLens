
from typing import Optional

from fastapi import APIRouter, Depends, File, Header, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ...database import get_db
from ...gateway.dependencies import get_optional_user
from ...guest_quota import (
    reserve_guest_scan,
    refund_guest_scan,
    validate_guest_id,
)
from ...models import User
from ..media.service import validate_image_upload, read_image_upload
from . import service
from .schemas import RecognitionOut

from ...gateway.dependencies import get_current_user, get_optional_user
from .schemas import FoodDetectionCreate, FoodDetectionOut, RecognitionOut

guest_detections_router = APIRouter(
    prefix="/api/guest/food-detections",
    tags=["Vision Guest"],
)


@guest_detections_router.post("", response_model=RecognitionOut)
async def create_guest_food_detection(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """Mendeteksi makanan untuk guest tanpa token dan tanpa menyimpan hasil ke DB.

    Catatan: Rate limit per IP di middleware bersifat soft limit untuk
    pengendalian pemakaian/biaya API, bukan kontrol keamanan.
    """

    metadata = validate_image_upload(image)
    image_bytes = await read_image_upload(image)
    recognition, _, _ = await service.analyze_image(
        image_bytes=image_bytes,
        content_type=metadata.content_type,
        db=db,
    )
    return recognition

detections_router = APIRouter(prefix="/api/food-detections", tags=["Vision"])


@detections_router.post("", response_model=FoodDetectionOut, status_code=201)
async def create_food_detection(
    payload: FoodDetectionCreate,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Mendeteksi makanan dari foto yang sudah diunggah dan menyimpan riwayat."""

    return await service.run_food_detection(
        image_id=payload.image_id,
        user_id=user.id,
        db=db,
    )

router = APIRouter(prefix="/api/vision", tags=["Vision"])


@router.post("/recognize", response_model=RecognitionOut)
async def recognize(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: Optional[User] = Depends(get_optional_user),
    x_guest_id: Optional[str] = Header(None),
):
    metadata = validate_image_upload(image)

    guest_id: Optional[str] = None
    guest_remaining: Optional[int] = None

    if user is None:
        guest_id = validate_guest_id(x_guest_id)
        guest_remaining = reserve_guest_scan(db, guest_id)

    try:
        image_bytes = await read_image_upload(image)

        result = await service.run_recognition(
            image_bytes=image_bytes,
            content_type=metadata.content_type,
            db=db,
            user_id=user.id if user else None,
            original_filename=metadata.filename,
        )
    except HTTPException:
        if guest_id:
            refund_guest_scan(db, guest_id)
        raise

    result.guestRemaining = guest_remaining
    return result
