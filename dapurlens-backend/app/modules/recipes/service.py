
from fastapi import HTTPException, status
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ...models import Food, Ingredient, RecipeStep, User
from ...utils import slugify
from .schemas import FoodCreate, FoodOut, FoodUpdate


def to_food_out(food: Food) -> FoodOut:
    # Mendukung relasi baru dan objek pengujian dengan format lama.
    ingredient_items = getattr(food, "ingredient_items", None)
    recipe_steps = getattr(food, "recipe_steps", None)

    ingredients = (
        [item.item_text for item in ingredient_items]
        if ingredient_items is not None
        else getattr(food, "ingredients", [])
    )

    steps = (
        [step.instruction for step in recipe_steps]
        if recipe_steps is not None
        else getattr(food, "steps", [])
    )

    return FoodOut(
	id=getattr(food, "id", None),
        slug=food.slug,
        name=food.name,
        region=food.region,
        tags=food.tags,
        emoji=food.emoji,
        description=food.description,
        gradientFrom=food.gradient_from,
        gradientTo=food.gradient_to,
        ingredients=ingredients,
        steps=steps,
        ownerId=food.owner_id,
        viewCount=getattr(food, "view_count", 0) or 0,
    )


def can_modify_food(user: User, food: Food) -> bool:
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
    food = _get_food_or_404(db, slug)
    food.view_count = (getattr(food, "view_count", 0) or 0) + 1
    db.commit()
    db.refresh(food)
    return to_food_out(food)


def create_food(
    db: Session,
    payload: FoodCreate,
    user: User | None = None,
    owner_id: int | None = None,
) -> FoodOut:
    resolved_owner_id = user.id if user is not None else owner_id
    if resolved_owner_id is None:
        raise ValueError("owner_id atau user wajib diisi")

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
        owner_id=resolved_owner_id,
    )

    food.ingredient_items = [
        Ingredient(item_text=item, sort_order=index)
        for index, item in enumerate(payload.ingredients, start=1)
    ]

    food.recipe_steps = [
        RecipeStep(instruction=step, step_number=index)
        for index, step in enumerate(payload.steps, start=1)
    ]

    db.add(food)

    if user is not None and user.role == "PENGGUNA":
        user.role = "KREATOR"
        db.add(user)

    db.commit()
    db.refresh(food)
    if user is not None:
        db.refresh(user)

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
        if field == "ingredients":
            food.ingredient_items = [
                Ingredient(item_text=item, sort_order=index)
                for index, item in enumerate(value, start=1)
            ]
        elif field == "steps":
            food.recipe_steps = [
                RecipeStep(instruction=step, step_number=index)
                for index, step in enumerate(value, start=1)
            ]
        else:
            setattr(food, field_map.get(field, field), value)

    db.commit()
    db.refresh(food)

    return to_food_out(food)


def delete_food(db: Session, slug: str, user: User) -> None:
    food = _get_food_or_404(db, slug)
    _ensure_can_modify(user, food)

    db.delete(food)
    db.commit()
