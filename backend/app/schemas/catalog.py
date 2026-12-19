import uuid
from datetime import datetime
from enum import StrEnum

from pydantic import Field

from app.models import Grade, ProductKind
from app.schemas.common import In, Out


class Sort(StrEnum):
    newest = "newest"
    price_asc = "price_asc"
    price_desc = "price_desc"
    title = "title"
    year = "year"


class GenreOut(Out):
    slug: str
    name: str


class GenreCount(GenreOut):
    products: int


class ArtistOut(Out):
    slug: str
    name: str
    country: str | None = None


class ArtistDetail(ArtistOut):
    bio: str | None = None


class TrackOut(Out):
    position: str
    title: str
    duration_s: int | None = None


class RecordOut(Out):
    artist: ArtistOut
    label: str | None = None
    year: int | None = None
    format: str
    discs: int
    rpm: int
    weight_g: int | None = None
    media_grade: Grade
    sleeve_grade: Grade
    pressing_country: str | None = None
    is_first_press: bool
    tracks: list[TrackOut] = []


class ProductCard(Out):
    id: uuid.UUID
    slug: str
    kind: ProductKind
    title: str
    subtitle: str | None = None
    price_cents: int
    image_url: str | None = None
    in_stock: bool
    artist: str | None = None
    year: int | None = None
    grade: Grade | None = None


class ProductDetail(ProductCard):
    sku: str
    description: str | None = None
    stock: int
    specs: dict
    genres: list[GenreOut]
    record: RecordOut | None = None
    rating: float | None = None
    reviews: int = 0
    created_at: datetime


class SearchHit(ProductCard):
    score: float


class Suggestion(Out):
    type: str  # "product" or "artist"
    slug: str
    label: str


class ProductCreate(In):
    sku: str = Field(min_length=3, max_length=40, pattern=r"^[A-Z0-9-]+$")
    kind: ProductKind
    title: str = Field(min_length=1, max_length=200)
    subtitle: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    price_cents: int = Field(ge=0, le=10_000_000)
    stock: int = Field(default=0, ge=0, le=10_000)
    image_url: str | None = Field(default=None, max_length=500, pattern=r"^https://")
    specs: dict = Field(default_factory=dict)
    is_published: bool = True


class ProductUpdate(In):
    title: str | None = Field(default=None, min_length=1, max_length=200)
    subtitle: str | None = Field(default=None, max_length=200)
    description: str | None = Field(default=None, max_length=5000)
    price_cents: int | None = Field(default=None, ge=0, le=10_000_000)
    stock: int | None = Field(default=None, ge=0, le=10_000)
    image_url: str | None = Field(default=None, max_length=500, pattern=r"^https://")
    specs: dict | None = None
    is_published: bool | None = None
