from datetime import datetime
from typing import Literal, Optional

from pydantic import BaseModel, Field

from ..recipes.schemas import FoodOut


class RecognitionCandidateOut(BaseModel):
    slug: str
    name: str
    confidence: float


class RecognitionOut(BaseModel):
    status: Literal["MATCHED", "UNCERTAIN", "NOT_RECOGNIZED"]
    matched: bool
    food: Optional[FoodOut] = None
    confidence: float = 0.0
    candidates: list[RecognitionCandidateOut] = Field(default_factory=list)
    message: str = ""
    guestRemaining: Optional[int] = None


class FoodDetectionCreate(BaseModel):
    image_id: int


class FoodDetectionOut(BaseModel):
    id: int
    image_id: int
    status: Literal["MATCHED", "UNCERTAIN", "NOT_RECOGNIZED"]
    confidence: float = 0.0
    best_recipe: Optional[FoodOut] = None
    candidates: list[RecognitionCandidateOut] = Field(default_factory=list)
    message: str = ""
    created_at: Optional[datetime] = None


class FoodDetectionSummaryOut(BaseModel):
    id: int
    image_id: int
    status: Literal["MATCHED", "UNCERTAIN", "NOT_RECOGNIZED"]
    confidence: float = 0.0
    best_recipe_slug: Optional[str] = None
    best_recipe_name: Optional[str] = None
    created_at: Optional[datetime] = None