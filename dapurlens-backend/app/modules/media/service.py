from fastapi import HTTPException, UploadFile

from .schemas import ImageUploadMetadata


def validate_image_upload(image: UploadFile) -> ImageUploadMetadata:
    """Memvalidasi tipe gambar dan mengambil metadata."""

    if not image.content_type or not image.content_type.startswith("image/"):
        raise HTTPException(
            status_code=400,
            detail="File harus berupa gambar",
        )

    return ImageUploadMetadata(
        content_type=image.content_type,
        filename=image.filename,
    )


async def read_image_upload(image: UploadFile) -> bytes:
    """Membaca isi file gambar."""

    return await image.read()
