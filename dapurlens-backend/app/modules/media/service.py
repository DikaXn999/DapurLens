
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from ...models import Image
from .schemas import ImageUploadMetadata
from .storage import LocalStorageAdapter, StorageAdapter

MAX_IMAGE_SIZE = 5 * 1024 * 1024  # 5 MiB

ALLOWED_IMAGE_TYPES = {
    "image/jpeg",
    "image/png",
    "image/webp",
}


def validate_image_upload(image: UploadFile) -> ImageUploadMetadata:
    """Memvalidasi tipe gambar dan mengambil metadata."""

    if image.content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(
            status_code=400,
            detail="Format gambar harus JPEG, PNG, atau WebP",
        )

    return ImageUploadMetadata(
        content_type=image.content_type,
        filename=image.filename,
    )


async def read_image_upload(image: UploadFile) -> bytes:
    """Membaca gambar dengan batas ukuran maksimal 5 MiB."""

    image_bytes = await image.read(MAX_IMAGE_SIZE + 1)

    if len(image_bytes) > MAX_IMAGE_SIZE:
        raise HTTPException(
            status_code=400,
            detail="Ukuran gambar maksimal 5 MB",
        )

    if not image_bytes:
        raise HTTPException(
            status_code=400,
            detail="File gambar tidak boleh kosong",
        )

    return image_bytes


class MediaService:
    """Mengelola penyimpanan foto melalui StorageAdapter."""

    def __init__(self, storage: StorageAdapter | None = None):
        self.storage = storage or LocalStorageAdapter()

    def save_image(
        self,
        file_bytes: bytes,
        content_type: str,
        uploader_id: int,
        original_filename: str | None,
        db: Session,
    ) -> Image:
        """Menyimpan foto dan metadata ke database."""

        try:
            storage_key = self.storage.put(file_bytes, content_type)
        except ValueError as exc:
            raise HTTPException(
                status_code=400,
                detail=str(exc),
            ) from exc
        except OSError as exc:
            raise HTTPException(
                status_code=500,
                detail="Gagal menyimpan foto",
            ) from exc

        image = Image(
            uploader_id=uploader_id,
            storage_key=storage_key,
            original_filename=original_filename,
            content_type=content_type,
        )

        try:
            db.add(image)
            db.commit()
            db.refresh(image)
            return image
        except Exception:
            db.rollback()

            try:
                self.storage.delete(storage_key)
            except (OSError, ValueError):
                pass

            raise

    def get_image_for_owner(
        self,
        image_id: int,
        user_id: int,
        db: Session,
    ) -> Image:
        """Mengambil metadata foto hanya jika dimiliki pengguna."""

        image = (
            db.query(Image)
            .filter(
                Image.id == image_id,
                Image.uploader_id == user_id,
            )
            .first()
        )

        if image is None:
            raise HTTPException(
                status_code=404,
                detail="Foto tidak ditemukan",
            )

        return image

    def get_image_content_for_owner(
        self,
        image_id: int,
        user_id: int,
        db: Session,
    ) -> tuple[Image, bytes]:
        """Mengambil isi foto hanya jika dimiliki pengguna."""

        image = self.get_image_for_owner(
            image_id=image_id,
            user_id=user_id,
            db=db,
        )

        try:
            image_bytes = self.storage.get(image.storage_key)
        except FileNotFoundError as exc:
            raise HTTPException(
                status_code=404,
                detail="File foto tidak ditemukan",
            ) from exc
        except (OSError, ValueError) as exc:
            raise HTTPException(
                status_code=500,
                detail="Gagal membaca file foto",
            ) from exc

        return image, image_bytes
