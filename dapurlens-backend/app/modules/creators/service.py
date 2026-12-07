from sqlalchemy.orm import Session

from ...models import Food, User


def get_creator_stats(db: Session, creator: User) -> dict:
    recipes = (
        db.query(Food)
        .filter(Food.owner_id == creator.id)
        .all()
    )

    return {
        "total_recipes": len(recipes),
        "total_views": sum(
            getattr(recipe, "view_count", 0) or 0
            for recipe in recipes
        ),
    }
