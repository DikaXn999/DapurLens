
from fastapi import APIRouter, Depends, File, UploadFile, Response
from sqlalchemy.orm import Session

from ...database import get_db
from ...gateway.dependencies import get_current_user
from ...models import User
from .schemas import ImageOut
from .service import (
    MediaService,
    read_image_upload,
    validate_image_upload,
)

router = APIRouter(prefix="/api/images", tags=["Media"])


@router.post("", response_model=ImageOut, status_code=201)
async def upload_image(
    image: UploadFile = File(...),
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Mengunggah foto milik pengguna yang sedang login."""

    metadata = validate_image_upload(image)
    image_bytes = await read_image_upload(image)

    media_service = MediaService()

    return media_service.save_image(
        file_bytes=image_bytes,
        content_type=metadata.content_type,
        uploader_id=user.id,
        original_filename=metadata.filename,
        db=db,
    )


@router.get("/{image_id}", response_model=None)
def get_image(
    image_id: int,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    """Mengambil foto asli hanya jika dimiliki pengguna."""

    media_service = MediaService()

    image, image_bytes = media_service.get_image_content_for_owner(
        image_id=image_id,
        user_id=user.id,
        db=db,
    )

    return Response(
        content=image_bytes,
        media_type=image.content_type,
        headers={
            "Content-Disposition": "inline",
        },
    )
