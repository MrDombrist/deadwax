"""Checkout and order life cycle

Checkout is one transaction:
1. lock the products of the cart with SELECT ... FOR UPDATE, always in id order so two
   checkouts can not deadlock each other
2. check stock and take it, two people can not both buy the last copy of a record
3. re-price custom builds from the current catalog
4. copy titles and prices into order lines, later price changes do not touch the order
"""

import uuid

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import Conflict, NotFound, Unprocessable
from app.models import Build, CartItem, Order, OrderItem, OrderStatus, Product, Role, User
from app.schemas.common import Page, Paging
from app.schemas.shop import OrderCard, OrderCreate, OrderItemOut, OrderOut
from app.security.tokens import short_code
from app.services import configurator
from app.services.audit import audit

# where an order may go from each status. Anything else is refused
TRANSITIONS: dict[OrderStatus, set[OrderStatus]] = {
    OrderStatus.pending: {OrderStatus.paid, OrderStatus.cancelled},
    OrderStatus.paid: {OrderStatus.in_production, OrderStatus.shipped, OrderStatus.cancelled},
    OrderStatus.in_production: {OrderStatus.shipped},
    OrderStatus.shipped: {OrderStatus.delivered},
    OrderStatus.delivered: set(),
    OrderStatus.cancelled: set(),
}


def _number() -> str:
    return "DW-" + short_code(8).upper()


async def _out(session: AsyncSession, order: Order) -> OrderOut:
    build_ids = [i.build_id for i in order.items if i.build_id]
    codes = {}
    if build_ids:
        codes = dict(
            (
                await session.execute(
                    select(Build.id, Build.share_code).where(Build.id.in_(build_ids))
                )
            ).all()
        )
    return OrderOut(
        id=order.id,
        number=order.number,
        status=order.status,
        total_cents=order.total_cents,
        shipping=order.shipping,
        note=order.note,
        created_at=order.created_at,
        items=[
            OrderItemOut(
                title=i.title,
                unit_price_cents=i.unit_price_cents,
                quantity=i.quantity,
                product_id=i.product_id,
                build_code=codes.get(i.build_id) if i.build_id else None,
            )
            for i in order.items
        ],
    )


async def checkout(
    session: AsyncSession, user: User, data: OrderCreate, ip: str | None
) -> OrderOut:
    items: list[OrderItem] = []

    cart = []
    if data.use_cart:
        cart = list(await session.scalars(select(CartItem).where(CartItem.user_id == user.id)))
    if cart:
        ids = sorted(c.product_id for c in cart)
        locked = {
            p.id: p
            for p in await session.scalars(
                select(Product).where(Product.id.in_(ids)).order_by(Product.id).with_for_update()
            )
        }
        for c in sorted(cart, key=lambda c: c.product_id):
            p = locked[c.product_id]
            if not p.is_published:
                raise Conflict(f"{p.title} is no longer sold, remove it from the cart")
            if p.stock < c.quantity:
                raise Conflict(
                    f"Only {p.stock} left of {p.title}" if p.stock else f"{p.title} just sold out"
                )
            p.stock -= c.quantity
            items.append(
                OrderItem(
                    product_id=p.id,
                    title=p.title,
                    unit_price_cents=p.price_cents,
                    quantity=c.quantity,
                )
            )

    for code in dict.fromkeys(data.builds):  # keeps order, drops duplicates
        build = await configurator.get_build(session, code)
        if build.user_id not in (None, user.id):
            raise NotFound("Build not found")
        build.user_id = user.id
        ev = configurator.evaluate(build.model, build.selections)
        if not ev.valid:
            raise Conflict(f"Build {code} can not be made anymore: " + "; ".join(ev.problems))
        title = f"Custom {build.model.name}" + (f" · {build.title}" if build.title else "")
        items.append(
            OrderItem(
                build_id=build.id, title=title[:200], unit_price_cents=ev.price_cents, quantity=1
            )
        )

    if not items:
        raise Unprocessable("Nothing to order: the cart is empty and no builds were given")

    order = Order(
        number=_number(),
        user_id=user.id,
        status=OrderStatus.pending,
        total_cents=sum(i.unit_price_cents * i.quantity for i in items),
        shipping=data.shipping.model_dump(),
        note=data.note,
        items=items,
    )
    session.add(order)
    for c in cart:
        await session.delete(c)
    await session.flush()
    audit(
        session,
        "order.created",
        actor_id=user.id,
        entity="order",
        entity_id=order.id,
        payload={"number": order.number, "total_cents": order.total_cents},
        ip=ip,
    )
    await session.commit()
    return await _out(session, order)


async def _load(
    session: AsyncSession, order_id: uuid.UUID, user: User, *, lock: bool = False
) -> Order:
    stmt = select(Order).where(Order.id == order_id).options(selectinload(Order.items))
    if user.role != Role.admin:
        stmt = stmt.where(Order.user_id == user.id)  # somebody else's order is simply not found
    if lock:
        stmt = stmt.with_for_update(of=Order)
    order = await session.scalar(stmt)
    if order is None:
        raise NotFound("Order not found")
    return order


async def my_orders(session: AsyncSession, user: User, paging: Paging) -> Page[OrderCard]:
    base = select(Order).where(Order.user_id == user.id)
    total = await session.scalar(select(func.count()).select_from(base.subquery())) or 0
    rows = await session.scalars(
        base.order_by(Order.created_at.desc()).offset(paging.offset).limit(paging.size)
    )
    return Page(
        items=[OrderCard.model_validate(o) for o in rows],
        total=total,
        page=paging.page,
        size=paging.size,
    )


async def get_order(session: AsyncSession, order_id: uuid.UUID, user: User) -> OrderOut:
    return await _out(session, await _load(session, order_id, user))


async def _restock(session: AsyncSession, order: Order) -> None:
    ids = sorted(i.product_id for i in order.items if i.product_id)
    if not ids:
        return
    products = {
        p.id: p
        for p in await session.scalars(
            select(Product).where(Product.id.in_(ids)).order_by(Product.id).with_for_update()
        )
    }
    for i in order.items:
        if i.product_id:
            products[i.product_id].stock += i.quantity


async def change_status(
    session: AsyncSession, order_id: uuid.UUID, new: OrderStatus, actor: User, ip: str | None
) -> OrderOut:
    order = await _load(session, order_id, actor, lock=True)
    old = order.status
    if new not in TRANSITIONS[old]:
        raise Conflict(f"Order can not go from {old.value} to {new.value}")
    if new == OrderStatus.cancelled:
        await _restock(session, order)
    order.status = new
    who = "admin" if actor.role == Role.admin and actor.id != order.user_id else "order"
    audit(
        session,
        f"{who}.order_status",
        actor_id=actor.id,
        entity="order",
        entity_id=order.id,
        payload={"from": old.value, "to": new.value},
        ip=ip,
    )
    await session.commit()
    return await _out(session, order)


async def customer_action(
    session: AsyncSession, order_id: uuid.UUID, new: OrderStatus, user: User, ip: str | None
) -> OrderOut:
    """A customer may only pay a pending order or cancel it before production starts"""
    order = await _load(session, order_id, user)
    if order.user_id != user.id:
        raise NotFound("Order not found")
    allowed = {
        OrderStatus.pending: {OrderStatus.paid, OrderStatus.cancelled},
        OrderStatus.paid: {OrderStatus.cancelled},
    }
    if new not in allowed.get(order.status, set()):
        raise Conflict(
            f"This order is {order.status.value.replace('_', ' ')} and can not be changed now"
        )
    return await change_status(session, order_id, new, user, ip)
