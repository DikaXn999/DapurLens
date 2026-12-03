from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ...models import Food, User
from ...utils import slugify
from .schemas import FoodCreate, FoodOut, FoodUpdate


def to_food_out(food: Food) -> FoodOut:
    return FoodOut(
        slug=food.slug,
        name=food.name,
        region=food.region,
        tags=food.tags,
        emoji=food.emoji,
        description=food.description,
        gradientFrom=food.gradient_from,
        gradientTo=food.gradient_to,
        ingredients=food.ingredients,
        steps=food.steps,
        ownerId=food.owner_id,
    )


def can_modify_food(user: User, food: Food) -> bool:
    """Admin boleh semua. Selain itu hanya pemilik resep.
    Resep tanpa pemilik (seed) hanya bisa dikelola Admin."""
    if user.role == "ADMIN":
        return True
    return food.owner_id is not None and food.owner_id == user.id


def _get_food_or_404(db: Session, slug: str) -> Food:
    food = db.query(Food).filter(Food.slug == slug).first()
    if not food:
        raise HTTPException(status_code=404, detail="Makanan tidak ditemukan")
    return food


def _ensure_can_modify(user: User, food: Food) -> None:
    if not can_modify_food(user, food):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Anda tidak memiliki izin untuk mengubah resep ini",
        )


def list_foods(db: Session, tag: str | None = None, q: str | None = None):
    query = db.query(Food)

    if tag and tag != "all":
        query = query.filter(Food.tags.any(tag))

    if q:
        keyword = f"%{q}%"
        query = query.filter(
            or_(Food.name.ilike(keyword), Food.region.ilike(keyword))
        )

    return [to_food_out(food) for food in query.all()]


def get_food(db: Session, slug: str) -> FoodOut:
    return to_food_out(_get_food_or_404(db, slug))


def create_food(db: Session, payload: FoodCreate, owner_id: int) -> FoodOut:
    base_slug = slugify(payload.name)
    slug = base_slug
    suffix = 2

    while db.query(Food).filter(Food.slug == slug).first() is not None:
        slug = f"{base_slug}-{suffix}"
        suffix += 1

    food = Food(
        slug=slug,
        name=payload.name,
        region=payload.region,
        tags=payload.tags,
        emoji=payload.emoji,
        description=payload.description,
        gradient_from=payload.gradientFrom,
        gradient_to=payload.gradientTo,
        ingredients=payload.ingredients,
        steps=payload.steps,
        owner_id=owner_id,
    )

    db.add(food)
    db.commit()
    db.refresh(food)

    return to_food_out(food)


def update_food(db: Session, slug: str, payload: FoodUpdate, user: User) -> FoodOut:
    food = _get_food_or_404(db, slug)
    _ensure_can_modify(user, food)

    updates = payload.model_dump(exclude_unset=True)
    field_map = {
        "gradientFrom": "gradient_from",
        "gradientTo": "gradient_to",
    }

    for field, value in updates.items():
        setattr(food, field_map.get(field, field), value)

    db.commit()
    db.refresh(food)

    return to_food_out(food)


def delete_food(db: Session, slug: str, user: User) -> None:
    food = _get_food_or_404(db, slug)
    _ensure_can_modify(user, food)

    db.delete(food)
    db.commit()