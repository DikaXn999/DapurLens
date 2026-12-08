from pydantic import BaseModel


class CreatorStatsOut(BaseModel):
    total_recipes: int
    total_views: int
