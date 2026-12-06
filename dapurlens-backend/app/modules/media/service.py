
from fastapi import HTTPException, UploadFile
from sqlalchemy.orm import Session

from ...models import Image
from .schemas import ImageUploadMetadata
from .storage import LocalStorageAdapter, StorageAdapter


def validate_image_upload(image: UploadFile) -> ImageUploadMetadata:
    """Memvalidasi tipe gambar dan mengambil metadata."""

    allowed_types = {
        "image/jpeg",
        "image/png",
        "image/webp",
    }

    if image.content_type not in allowed_types:
        raise HTTPException(
            status_code=400,
            detail="Format gambar harus JPEG, PNG, atau WebP",
        )

    return ImageUploadMetadata(
        content_type=image.content_type,
        filename=image.filename,
    )


async def read_image_upload(image: UploadFile) -> bytes:
    """Membaca isi file gambar."""

    return await image.read()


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
