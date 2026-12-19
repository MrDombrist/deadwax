import uuid
from datetime import datetime

from pydantic import Field

from app.models import OrderStatus
from app.schemas.catalog import ProductCard
from app.schemas.common import In, Out
from app.schemas.configurator import ShareCode


class CartQuantity(In):
    quantity: int = Field(ge=1, le=10)


class CartLine(Out):
    product: ProductCard
    quantity: int
    line_cents: int
    available: bool  # false when stock dropped below the quantity since it was added


class CartOut(Out):
    items: list[CartLine]
    count: int
    subtotal_cents: int


class ReviewIn(In):
    rating: int = Field(ge=1, le=5)
    body: str = Field(min_length=10, max_length=2000)


class ReviewUpdate(In):
    rating: int | None = Field(default=None, ge=1, le=5)
    body: str | None = Field(default=None, min_length=10, max_length=2000)


class ReviewOut(Out):
    id: uuid.UUID
    rating: int
    body: str
    author: str
    verified: bool  # the author has a paid order with this product
    created_at: datetime


class Shipping(In):
    name: str = Field(min_length=2, max_length=80)
    line1: str = Field(min_length=3, max_length=120)
    line2: str | None = Field(default=None, max_length=120)
    city: str = Field(min_length=2, max_length=60)
    zip: str = Field(min_length=2, max_length=12, pattern=r"^[A-Za-z0-9 -]+$")
    country: str = Field(pattern=r"^[A-Z]{2}$", description="ISO 3166 alpha-2")
    phone: str | None = Field(default=None, max_length=20, pattern=r"^\+?[0-9 ()-]{6,20}$")


class OrderCreate(In):
    shipping: Shipping
    note: str | None = Field(default=None, max_length=500)
    use_cart: bool = True
    # share codes of saved custom builds to order along with the cart
    builds: list[ShareCode] = Field(default_factory=list, max_length=5)


class OrderItemOut(Out):
    title: str
    unit_price_cents: int
    quantity: int
    product_id: uuid.UUID | None = None
    build_code: str | None = None


class OrderOut(Out):
    id: uuid.UUID
    number: str
    status: OrderStatus
    total_cents: int
    shipping: dict
    note: str | None = None
    items: list[OrderItemOut]
    created_at: datetime


class OrderCard(Out):
    id: uuid.UUID
    number: str
    status: OrderStatus
    total_cents: int
    created_at: datetime


class StatusChange(In):
    status: OrderStatus
