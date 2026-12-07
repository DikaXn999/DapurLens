import asyncio
from io import BytesIO

import pytest
from fastapi import HTTPException, UploadFile
from starlette.datastructures import Headers

from app.modules.media.service import (
    ALLOWED_IMAGE_TYPES,
    MAX_IMAGE_SIZE,
    read_image_upload,
    validate_image_upload,
)


def make_upload(
    content_type: str,
    file_bytes: bytes = b"test-image",
) -> UploadFile:
    return UploadFile(
        file=BytesIO(file_bytes),
        filename="test-image",
        headers=Headers({"content-type": content_type}),
    )

@pytest.mark.parametrize(
    "content_type",
    ["image/jpeg", "image/png", "image/webp"],
)
def test_validate_accepts_allowed_image_types(content_type):
    image = make_upload(content_type)

    metadata = validate_image_upload(image)

    assert metadata.content_type == content_type


@pytest.mark.parametrize(
    "content_type",
    ["image/gif", "image/bmp", "image/svg+xml", "application/pdf"],
)
def test_validate_rejects_unsupported_image_types(content_type):
    image = make_upload(content_type)

    with pytest.raises(HTTPException) as exc:
        validate_image_upload(image)

    assert exc.value.status_code == 400
    assert "JPEG, PNG, atau WebP" in exc.value.detail


def test_allowed_image_types_constant():
    assert ALLOWED_IMAGE_TYPES == {
        "image/jpeg",
        "image/png",
        "image/webp",
    }


def test_read_accepts_file_at_maximum_size():
    image_bytes = b"a" * MAX_IMAGE_SIZE
    image = make_upload("image/jpeg", image_bytes)

    result = asyncio.run(read_image_upload(image))

    assert len(result) == MAX_IMAGE_SIZE


def test_read_rejects_file_exceeding_maximum_size():
    image_bytes = b"a" * (MAX_IMAGE_SIZE + 1)
    image = make_upload("image/jpeg", image_bytes)

    with pytest.raises(HTTPException) as exc:
        asyncio.run(read_image_upload(image))

    assert exc.value.status_code == 400
    assert "maksimal 5 MB" in exc.value.detail


def test_read_rejects_empty_file():
    image = make_upload("image/jpeg", b"")

    with pytest.raises(HTTPException) as exc:
        asyncio.run(read_image_upload(image))

    assert exc.value.status_code == 400
    assert "tidak boleh kosong" in exc.value.detail
