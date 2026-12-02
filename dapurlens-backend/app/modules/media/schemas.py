from typing import Optional

from pydantic import BaseModel


class ImageUploadMetadata(BaseModel):
    content_type: str
    filename: Optional[str] = None
