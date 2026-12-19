"""Cart, wishlist and reviews. Every query is scoped to the signed in user"""

import uuid

from sqlalchemy import delete, exists, func, select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import Conflict, NotFound
from app.models import (
    CartItem,
    Order,
    OrderItem,
    OrderStatus,
    Product,
    RecordDetails,
    Review,
    Role,
    User,
    WishlistItem,
)
from app.schemas.catalog import ProductCard
from app.schemas.common import Page, Paging
from app.schemas.shop import CartLine, CartOut, ReviewIn, ReviewOut, ReviewUpdate
from app.services.audit import audit
from app.services.catalog import card

PAID = (OrderStatus.paid, OrderStatus.in_production, OrderStatus.shipped, OrderStatus.delivered)


async def _sellable(session: AsyncSession, product_id: uuid.UUID) -> Product:
    p = await session.get(Product, product_id)
    if p is None or not p.is_published:
        raise NotFound("Product not found")
    return p


# cart


async def cart(session: AsyncSession, user: User) -> CartOut:
    rows = await session.scalars(
        select(CartItem)
        .where(CartItem.user_id == user.id)
        .options(
            selectinload(CartItem.product)
            .selectinload(Product.record)
            .selectinload(RecordDetails.artist)
        )
        .order_by(CartItem.added_at)
    )
    lines = [
        CartLine(
            product=card(c.product),
            quantity=c.quantity,
            line_cents=c.product.price_cents * c.quantity,
            available=c.product.is_published and c.product.stock >= c.quantity,
        )
        for c in rows
    ]
    return CartOut(
        items=lines,
        count=sum(x.quantity for x in lines),
        subtotal_cents=sum(x.line_cents for x in lines),
    )


async def set_cart_item(
    session: AsyncSession, user: User, product_id: uuid.UUID, quantity: int
) -> CartOut:
    p = await _sellable(session, product_id)
    if p.stock < quantity:
        raise Conflict(f"Only {p.stock} left in stock" if p.stock else "Sold out")
    await session.execute(
        insert(CartItem)
        .values(user_id=user.id, product_id=p.id, quantity=quantity)
        .on_conflict_do_update(
            index_elements=["user_id", "product_id"], set_={"quantity": quantity}
        )
    )
    await session.commit()
    return await cart(session, user)


async def remove_cart_item(session: AsyncSession, user: User, product_id: uuid.UUID) -> CartOut:
    await session.execute(
        delete(CartItem).where(CartItem.user_id == user.id, CartItem.product_id == product_id)
    )
    await session.commit()
    return await cart(session, user)


async def clear_cart(session: AsyncSession, user: User) -> None:
    await session.execute(delete(CartItem).where(CartItem.user_id == user.id))
    await session.commit()


# wishlist


async def wishlist(session: AsyncSession, user: User) -> list[ProductCard]:
    rows = await session.scalars(
        select(WishlistItem)
        .where(WishlistItem.user_id == user.id)
        .options(
            selectinload(WishlistItem.product)
            .selectinload(Product.record)
            .selectinload(RecordDetails.artist)
        )
        .order_by(WishlistItem.added_at.desc())
    )
    return [card(w.product) for w in rows if w.product.is_published]


async def add_wish(session: AsyncSession, user: User, product_id: uuid.UUID) -> None:
    await _sellable(session, product_id)
    await session.execute(
        insert(WishlistItem).values(user_id=user.id, product_id=product_id).on_conflict_do_nothing()
    )
    await session.commit()


async def remove_wish(session: AsyncSession, user: User, product_id: uuid.UUID) -> None:
    await session.execute(
        delete(WishlistItem).where(
            WishlistItem.user_id == user.id, WishlistItem.product_id == product_id
        )
    )
    await session.commit()


# reviews


def _verified():
    return (
        exists()
        .where(
            OrderItem.product_id == Review.product_id,
            Order.id == OrderItem.order_id,
            Order.user_id == Review.user_id,
            Order.status.in_(PAID),
        )
        .correlate(Review)
    )


async def reviews(session: AsyncSession, product_id: uuid.UUID, paging: Paging) -> Page[ReviewOut]:
    base = select(Review).where(Review.product_id == product_id)
    total = await session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = await session.execute(
        select(Review, User.display_name, _verified().label("verified"))
        .join(User, User.id == Review.user_id)
        .where(Review.product_id == product_id)
        .order_by(Review.created_at.desc())
        .offset(paging.offset)
        .limit(paging.size)
    )
    items = [
        ReviewOut(
            id=r.id, rating=r.rating, body=r.body, author=name, verified=v, created_at=r.created_at
        )
        for r, name, v in rows
    ]
    return Page(items=items, total=total, page=paging.page, size=paging.size)


async def _review_out(session: AsyncSession, r: Review, user: User) -> ReviewOut:
    verified = await session.scalar(
        select(_verified()).select_from(Review).where(Review.id == r.id)
    )
    return ReviewOut(
        id=r.id,
        rating=r.rating,
        body=r.body,
        author=user.display_name,
        verified=bool(verified),
        created_at=r.created_at,
    )


async def add_review(
    session: AsyncSession, user: User, product_id: uuid.UUID, data: ReviewIn
) -> ReviewOut:
    r = Review(user_id=user.id, product_id=product_id, rating=data.rating, body=data.body)
    session.add(r)
    try:
        await session.commit()
    except IntegrityError as e:
        await session.rollback()
        raise Conflict("You already reviewed this product, edit that review instead") from e
    return await _review_out(session, r, user)


async def _own_review(session: AsyncSession, review_id: uuid.UUID, user: User) -> Review:
    r = await session.get(Review, review_id)
    # someone else's review looks exactly like a missing one
    if r is None or r.user_id != user.id:
        raise NotFound("Review not found")
    return r


async def update_review(
    session: AsyncSession, user: User, review_id: uuid.UUID, data: ReviewUpdate
) -> ReviewOut:
    r = await _own_review(session, review_id, user)
    for k, v in data.model_dump(exclude_none=True).items():
        setattr(r, k, v)
    await session.commit()
    return await _review_out(session, r, user)


async def delete_review(
    session: AsyncSession, user: User, review_id: uuid.UUID, ip: str | None
) -> None:
    r = await session.get(Review, review_id)
    if r is None:
        raise NotFound("Review not found")
    if r.user_id != user.id:
        if user.role != Role.admin:
            raise NotFound("Review not found")
        audit(
            session,
            "admin.review_deleted",
            actor_id=user.id,
            entity="review",
            entity_id=r.id,
            ip=ip,
        )
    await session.delete(r)
    await session.commit()
