import enum
import uuid

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Column,
    Computed,
    Enum,
    ForeignKey,
    Index,
    Integer,
    SmallInteger,
    String,
    Table,
    Text,
)
from sqlalchemy.dialects.postgresql import JSONB, TSVECTOR
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, Timestamps, UUIDPk


class ProductKind(enum.StrEnum):
    record = "record"
    turntable = "turntable"
    guitar = "guitar"
    furniture = "furniture"
    accessory = "accessory"


class Grade(enum.StrEnum):
    """Goldmine grading scale"""

    M = "M"
    NM = "NM"
    VGp = "VG+"
    VG = "VG"
    Gp = "G+"
    G = "G"


# stored as "VG+", not as python member name "VGp"
GradeType = Enum(Grade, name="grade", values_callable=lambda e: [g.value for g in e])


class Category(UUIDPk, Base):
    __tablename__ = "categories"

    slug: Mapped[str] = mapped_column(String(80), unique=True)
    name: Mapped[str] = mapped_column(String(80))
    kind: Mapped[ProductKind] = mapped_column(Enum(ProductKind, name="product_kind"))
    parent_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id"))
    position: Mapped[int] = mapped_column(SmallInteger, default=0)


class Artist(UUIDPk, Base):
    __tablename__ = "artists"

    slug: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(120), index=True)
    country: Mapped[str | None] = mapped_column(String(2))
    bio: Mapped[str | None] = mapped_column(Text)
    mbid: Mapped[str | None] = mapped_column(String(36), unique=True)


class Label(UUIDPk, Base):
    __tablename__ = "labels"

    slug: Mapped[str] = mapped_column(String(120), unique=True)
    name: Mapped[str] = mapped_column(String(120))


class Genre(UUIDPk, Base):
    __tablename__ = "genres"

    slug: Mapped[str] = mapped_column(String(40), unique=True)
    name: Mapped[str] = mapped_column(String(40))


product_genres = Table(
    "product_genres",
    Base.metadata,
    Column("product_id", ForeignKey("products.id", ondelete="CASCADE"), primary_key=True),
    Column("genre_id", ForeignKey("genres.id", ondelete="CASCADE"), primary_key=True),
)


class Product(UUIDPk, Timestamps, Base):
    __tablename__ = "products"
    __table_args__ = (
        CheckConstraint("price_cents >= 0", name="price_positive"),
        CheckConstraint("stock >= 0", name="stock_positive"),
        Index("ix_products_search", "search_vector", postgresql_using="gin"),
        Index(
            "ix_products_title_trgm",
            "title",
            postgresql_using="gin",
            postgresql_ops={"title": "gin_trgm_ops"},
        ),
    )

    sku: Mapped[str] = mapped_column(String(40), unique=True)
    slug: Mapped[str] = mapped_column(String(160), unique=True)
    kind: Mapped[ProductKind] = mapped_column(Enum(ProductKind, name="product_kind"), index=True)
    title: Mapped[str] = mapped_column(String(200))
    subtitle: Mapped[str | None] = mapped_column(String(200))
    description: Mapped[str | None] = mapped_column(Text)
    price_cents: Mapped[int] = mapped_column(Integer)
    stock: Mapped[int] = mapped_column(Integer, default=0)
    is_published: Mapped[bool] = mapped_column(Boolean, default=True, index=True)
    image_url: Mapped[str | None] = mapped_column(String(500))
    category_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("categories.id"))
    # free form specs for hardware: {"drive": "belt", "speeds": [33, 45]}
    specs: Mapped[dict] = mapped_column(JSONB, default=dict)
    # artist, label, tracks... filled by service, so search sees more than the title
    search_text: Mapped[str] = mapped_column(Text, default="")
    search_vector: Mapped[str] = mapped_column(
        TSVECTOR,
        Computed(
            "setweight(to_tsvector('simple', coalesce(title, '')), 'A') || "
            "setweight(to_tsvector('simple', coalesce(subtitle, '')), 'B') || "
            "setweight(to_tsvector('simple', coalesce(search_text, '')), 'C')",
            persisted=True,
        ),
    )

    category: Mapped[Category | None] = relationship()
    genres: Mapped[list[Genre]] = relationship(secondary=product_genres)
    record: Mapped["RecordDetails | None"] = relationship(
        back_populates="product", cascade="all, delete-orphan", uselist=False
    )


class RecordDetails(Base):
    __tablename__ = "record_details"

    product_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("products.id", ondelete="CASCADE"), primary_key=True
    )
    artist_id: Mapped[uuid.UUID] = mapped_column(ForeignKey("artists.id"), index=True)
    label_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("labels.id"))
    year: Mapped[int | None] = mapped_column(SmallInteger, index=True)
    format: Mapped[str] = mapped_column(String(20), default="LP")
    discs: Mapped[int] = mapped_column(SmallInteger, default=1)
    rpm: Mapped[int] = mapped_column(SmallInteger, default=33)
    weight_g: Mapped[int | None] = mapped_column(SmallInteger)
    media_grade: Mapped[Grade] = mapped_column(GradeType)
    sleeve_grade: Mapped[Grade] = mapped_column(GradeType)
    matrix: Mapped[str | None] = mapped_column(String(80))
    pressing_country: Mapped[str | None] = mapped_column(String(2))
    is_first_press: Mapped[bool] = mapped_column(Boolean, default=False)
    mbid: Mapped[str | None] = mapped_column(String(36))

    product: Mapped[Product] = relationship(back_populates="record")
    artist: Mapped[Artist] = relationship()
    label: Mapped[Label | None] = relationship()
    tracks: Mapped[list["Track"]] = relationship(
        order_by="Track.position", cascade="all, delete-orphan"
    )


class Track(UUIDPk, Base):
    __tablename__ = "tracks"

    record_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("record_details.product_id", ondelete="CASCADE"), index=True
    )
    position: Mapped[str] = mapped_column(String(4))
    title: Mapped[str] = mapped_column(String(200))
    duration_s: Mapped[int | None] = mapped_column(Integer)
