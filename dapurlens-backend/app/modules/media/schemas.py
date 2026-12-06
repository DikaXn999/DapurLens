from datetime import datetime
from typing import Optional

from pydantic import BaseModel, ConfigDict


class ImageUploadMetadata(BaseModel):
    content_type: str
    filename: Optional[str] = None


class ImageOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    uploader_id: int
    original_filename: Optional[str] = None
    content_type: str
    created_at: datetime