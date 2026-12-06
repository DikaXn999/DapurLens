
from sqlalchemy import (
    ARRAY,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import relationship
from sqlalchemy.ext.associationproxy import association_proxy

from .database import Base


class User(Base):
    """Model pengguna aplikasi."""

    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    hashed_password = Column(String, nullable=False)
    role = Column(
        String,
        nullable=False,
        default="PENGGUNA",
        server_default="PENGGUNA",
    )
    is_active = Column(
        Boolean,
        nullable=False,
        default=True,
        server_default="true",
    )
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    images = relationship("Image", back_populates="uploader", passive_deletes=True)
    food_detections = relationship(
        "FoodDetection",
        back_populates="user",
        passive_deletes=True,
    )


class Recipe(Base):
    """Model utama resep."""

    __tablename__ = "recipes"

    id = Column(Integer, primary_key=True, index=True)
    slug = Column(String, unique=True, index=True, nullable=False)
    name = Column(String, nullable=False)
    region = Column(String, nullable=False)
    tags = Column(ARRAY(String), nullable=False, default=list)
    emoji = Column(String, nullable=False)
    description = Column(String, nullable=False)
    gradient_from = Column(String, nullable=False)
    gradient_to = Column(String, nullable=False)

    is_viral = Column(Boolean, nullable=False, default=False, server_default="false")
    is_regional = Column(Boolean, nullable=False, default=False, server_default="false")
    view_count = Column(Integer, nullable=False, default=0, server_default="0")

    owner_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )

    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )

    ingredient_items = relationship(
        "Ingredient",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="Ingredient.sort_order",
    )

    recipe_steps = relationship(
        "RecipeStep",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="RecipeStep.step_number",
    )

    ingredients = association_proxy(
        "ingredient_items",
        "item_text",
        creator=lambda value: Ingredient(item_text=value),
    )

    steps = association_proxy(
        "recipe_steps",
        "instruction",
        creator=lambda value: RecipeStep(instruction=value),
    )

    best_food_detections = relationship(
        "FoodDetection",
        back_populates="best_recipe",
        foreign_keys="FoodDetection.best_recipe_id",
        passive_deletes=True,
    )

    detection_candidates = relationship(
        "DetectionCandidate",
        back_populates="recipe",
        passive_deletes=True,
    )


Food = Recipe


class Ingredient(Base):
    """Bahan-bahan dalam sebuah resep."""

    __tablename__ = "ingredients"

    id = Column(Integer, primary_key=True, index=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    item_text = Column(Text, nullable=False)
    sort_order = Column(Integer, nullable=False)

    recipe = relationship("Recipe", back_populates="ingredient_items")


class RecipeStep(Base):
    """Langkah-langkah memasak dalam sebuah resep."""

    __tablename__ = "recipe_steps"

    id = Column(Integer, primary_key=True, index=True)
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    step_number = Column(Integer, nullable=False)
    instruction = Column(Text, nullable=False)

    recipe = relationship("Recipe", back_populates="recipe_steps")


class Image(Base):
    """Metadata foto yang diunggah pengguna."""

    __tablename__ = "images"

    id = Column(Integer, primary_key=True, index=True)
    uploader_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    storage_key = Column(String, nullable=False, unique=True)
    original_filename = Column(String, nullable=True)
    content_type = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    uploader = relationship("User", back_populates="images")
    food_detections = relationship(
        "FoodDetection",
        back_populates="image",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class FoodDetection(Base):
    """Riwayat hasil pengenalan makanan."""

    __tablename__ = "food_detections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(
        Integer,
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    image_id = Column(
        Integer,
        ForeignKey("images.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    best_recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status = Column(String, nullable=False)
    confidence_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    user = relationship("User", back_populates="food_detections")
    image = relationship("Image", back_populates="food_detections")
    best_recipe = relationship(
        "Recipe",
        back_populates="best_food_detections",
        foreign_keys=[best_recipe_id],
    )
    candidates = relationship(
        "DetectionCandidate",
        back_populates="detection",
        cascade="all, delete-orphan",
        passive_deletes=True,
    )


class DetectionCandidate(Base):
    """Kandidat alternatif hasil pengenalan makanan."""

    __tablename__ = "detection_candidates"

    id = Column(Integer, primary_key=True, index=True)
    detection_id = Column(
        Integer,
        ForeignKey("food_detections.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    recipe_id = Column(
        Integer,
        ForeignKey("recipes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    confidence_score = Column(Float, nullable=False)

    detection = relationship("FoodDetection", back_populates="candidates")
    recipe = relationship("Recipe", back_populates="detection_candidates")


class GuestScan(Base):
    """Kuota pemindaian gratis untuk pengguna Guest."""

    __tablename__ = "guest_scans"

    guest_id = Column(String, primary_key=True)
    used = Column(Integer, nullable=False, default=0)
    updated_at = Column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
    )
