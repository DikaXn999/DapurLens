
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

    # Kompatibilitas dengan kode lama yang menggunakan list[str].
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

    recognition_results = relationship(
        "RecognitionResult",
        back_populates="food",
    )


# Alias agar kode lama yang mengimpor Food tetap berfungsi.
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


class RecognitionResult(Base):
    """Hasil pengenalan makanan."""

    __tablename__ = "recognition_results"

    id = Column(Integer, primary_key=True, index=True)
    food_id = Column(Integer, ForeignKey("recipes.id"), nullable=True)
    confidence_score = Column(Float, nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    food = relationship("Recipe", back_populates="recognition_results")
    candidates = relationship(
        "RecognitionCandidate",
        back_populates="recognition_result",
    )


class RecognitionCandidate(Base):
    """Kandidat alternatif hasil pengenalan makanan."""

    __tablename__ = "recognition_candidates"

    id = Column(Integer, primary_key=True, index=True)
    recognition_result_id = Column(
        Integer,
        ForeignKey("recognition_results.id"),
        nullable=False,
    )
    food_id = Column(Integer, ForeignKey("recipes.id"), nullable=False)
    confidence_score = Column(Float, nullable=False)

    recognition_result = relationship(
        "RecognitionResult",
        back_populates="candidates",
    )
    food = relationship("Recipe")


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
