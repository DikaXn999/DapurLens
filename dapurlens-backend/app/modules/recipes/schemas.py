from typing import Literal, Optional

from pydantic import BaseModel, ConfigDict, Field


FoodTag = Literal["viral", "daerah", "western"]


class FoodCreate(BaseModel):
    slug: Optional[str] = Field(None, description="Diabaikan: slug dibuat otomatis dari nama")
    name: str = Field(..., description="Name of the food item")
    region: str = Field(..., description="Region where the food is popular")
    tags: list[FoodTag] = Field(..., description="Tags associated with the food item")
    emoji: str = Field(..., description="Emoji representation of the food item")
    description: str = Field(..., description="Description of the food item")
    gradientFrom: str = Field(..., description="Starting color of the gradient for UI representation")
    gradientTo: str = Field(..., description="Ending color of the gradient for UI representation")
    ingredients: list[str] = Field(..., description="List of ingredients used in the food item")
    steps: list[str] = Field(..., description="List of steps to prepare the food item")


class FoodUpdate(BaseModel):
    name: Optional[str] = None
    region: Optional[str] = None
    tags: Optional[list[FoodTag]] = None
    emoji: Optional[str] = None
    description: Optional[str] = None
    gradientFrom: Optional[str] = None
    gradientTo: Optional[str] = None
    ingredients: Optional[list[str]] = None
    steps: Optional[list[str]] = None


class FoodOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: Optional[int] = None
    slug: str
    name: str
    region: str
    tags: list[str]
    emoji: str
    description: str
    gradientFrom: str
    gradientTo: str
    ingredients: list[str]
    steps: list[str]
    ownerId: Optional[int] = None
    viewCount: int = 0
