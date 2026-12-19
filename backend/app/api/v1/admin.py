"""Back office. Every write is audited: who, what, before and after, from which ip"""

import uuid
from datetime import datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request, status
from pydantic import Field, IPvAnyAddress
from slugify import slugify
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError

from app.api.deps import AdminUser, SessionDep
from app.core.errors import Conflict, NotFound, Unprocessable
from app.models import AuditLog, Order, OrderItem, OrderStatus, Product, ProductKind, Role, User
from app.schemas.auth import UserOut
from app.schemas.catalog import ProductCreate, ProductUpdate
from app.schemas.common import In, Out, Page, Paging, paging
from app.schemas.shop import OrderCard, OrderOut, StatusChange
from app.security.ratelimit import client_ip
from app.services import orders
from app.services.audit import audit
from app.services.shop import PAID

router = APIRouter(prefix="/admin", tags=["admin"])
PagingDep = Annotated[Paging, Depends(paging)]


class AdminProduct(Out):
    id: uuid.UUID
    sku: str
    slug: str
    kind: ProductKind
    title: str
    price_cents: int
    stock: int
    is_published: bool
    updated_at: datetime


class AdminUserOut(UserOut):
    is_active: bool
    locked_until: datetime | None
    lockouts: int


class UserPatch(In):
    role: Role | None = None
    is_active: bool | None = None
    unlock: bool = False


class AuditOut(Out):
    id: int
    actor_id: uuid.UUID | None
    action: str
    entity: str | None
    entity_id: str | None
    payload: dict
    ip: IPvAnyAddress | None
    created_at: datetime


class Stats(Out):
    users: int
    products: int
    low_stock: int = Field(description="published products with 1 or 2 left")
    orders_by_status: dict[str, int]
    revenue_cents: int
    top_products: list[dict]


async def _page(session, stmt, pg: Paging, schema):
    total = (
        await session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery())) or 0
    )
    rows = await session.scalars(stmt.offset(pg.offset).limit(pg.size))
    return Page(
        items=[schema.model_validate(r) for r in rows], total=total, page=pg.page, size=pg.size
    )


@router.get("/stats", response_model=Stats, summary="Numbers for the dashboard")
async def stats(admin: AdminUser, session: SessionDep) -> Stats:
    by_status = dict(
        (s.value, c)
        for s, c in await session.execute(select(Order.status, func.count()).group_by(Order.status))
    )
    revenue = await session.scalar(
        select(func.coalesce(func.sum(Order.total_cents), 0)).where(Order.status.in_(PAID))
    )
    top = await session.execute(
        select(OrderItem.title, func.sum(OrderItem.quantity).label("sold"))
        .join(Order, Order.id == OrderItem.order_id)
        .where(Order.status.in_(PAID))
        .group_by(OrderItem.title)
        .order_by(func.sum(OrderItem.quantity).desc())
        .limit(5)
    )
    return Stats(
        users=await session.scalar(select(func.count(User.id))) or 0,
        products=await session.scalar(select(func.count(Product.id))) or 0,
        low_stock=await session.scalar(
            select(func.count(Product.id)).where(
                Product.is_published.is_(True), Product.stock.between(1, 2)
            )
        )
        or 0,
        orders_by_status=by_status,
        revenue_cents=revenue or 0,
        top_products=[{"title": t, "sold": int(s)} for t, s in top],
    )


@router.get("/products", response_model=Page[AdminProduct], summary="All products, hidden ones too")
async def products(
    admin: AdminUser,
    session: SessionDep,
    pg: PagingDep,
    q: Annotated[str | None, Query(max_length=60)] = None,
    kind: ProductKind | None = None,
) -> Page[AdminProduct]:
    stmt = select(Product).order_by(Product.updated_at.desc(), Product.id)
    if q:
        stmt = stmt.where(
            Product.title.icontains(q, autoescape=True) | Product.sku.icontains(q, autoescape=True)
        )
    if kind:
        stmt = stmt.where(Product.kind == kind)
    return await _page(session, stmt, pg, AdminProduct)


@router.post(
    "/products",
    response_model=AdminProduct,
    status_code=status.HTTP_201_CREATED,
    summary="Add a product",
)
async def create_product(
    data: ProductCreate, request: Request, admin: AdminUser, session: SessionDep
) -> AdminProduct:
    if data.kind == ProductKind.record:
        raise Unprocessable(
            "Records come with artist and grading, add them through the seed or import"
        )
    p = Product(
        **data.model_dump(),
        slug=slugify(f"{data.title} {data.sku}", max_length=160),
        search_text=" ".join(filter(None, [data.kind.value, data.description or ""]))[:2000],
    )
    session.add(p)
    try:
        await session.flush()
    except IntegrityError as e:
        await session.rollback()
        raise Conflict("SKU or slug already exists") from e
    audit(
        session,
        "admin.product_created",
        actor_id=admin.id,
        entity="product",
        entity_id=p.id,
        payload={"sku": p.sku},
        ip=client_ip(request),
    )
    await session.commit()
    return AdminProduct.model_validate(p)


@router.patch(
    "/products/{product_id}",
    response_model=AdminProduct,
    summary="Edit price, stock, text or visibility",
)
async def update_product(
    product_id: uuid.UUID,
    data: ProductUpdate,
    request: Request,
    admin: AdminUser,
    session: SessionDep,
) -> AdminProduct:
    p = await session.get(Product, product_id, with_for_update=True)
    if p is None:
        raise NotFound("Product not found")
    changes = data.model_dump(exclude_unset=True)
    before = {k: getattr(p, k) for k in changes}
    for k, v in changes.items():
        setattr(p, k, v)
    audit(
        session,
        "admin.product_updated",
        actor_id=admin.id,
        entity="product",
        entity_id=p.id,
        payload={"before": before, "after": changes},
        ip=client_ip(request),
    )
    await session.commit()
    return AdminProduct.model_validate(p)


@router.delete(
    "/products/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Hide a product. Old orders still point at it, so it is never hard deleted",
)
async def hide_product(
    product_id: uuid.UUID, request: Request, admin: AdminUser, session: SessionDep
) -> None:
    p = await session.get(Product, product_id)
    if p is None:
        raise NotFound("Product not found")
    p.is_published = False
    audit(
        session,
        "admin.product_hidden",
        actor_id=admin.id,
        entity="product",
        entity_id=p.id,
        ip=client_ip(request),
    )
    await session.commit()


@router.get("/orders", response_model=Page[OrderCard], summary="All orders, filter by status")
async def all_orders(
    admin: AdminUser,
    session: SessionDep,
    pg: PagingDep,
    status_: Annotated[OrderStatus | None, Query(alias="status")] = None,
) -> Page[OrderCard]:
    stmt = select(Order).order_by(Order.created_at.desc(), Order.id)
    if status_:
        stmt = stmt.where(Order.status == status_)
    return await _page(session, stmt, pg, OrderCard)


@router.get("/orders/{order_id}", response_model=OrderOut, summary="Any order")
async def any_order(order_id: uuid.UUID, admin: AdminUser, session: SessionDep) -> OrderOut:
    return await orders.get_order(session, order_id, admin)


@router.patch(
    "/orders/{order_id}/status",
    response_model=OrderOut,
    summary="Move an order along its life cycle",
)
async def order_status(
    order_id: uuid.UUID, data: StatusChange, request: Request, admin: AdminUser, session: SessionDep
) -> OrderOut:
    return await orders.change_status(session, order_id, data.status, admin, client_ip(request))


@router.get(
    "/users", response_model=Page[AdminUserOut], summary="Accounts, search by email or name"
)
async def users(
    admin: AdminUser,
    session: SessionDep,
    pg: PagingDep,
    q: Annotated[str | None, Query(max_length=60)] = None,
) -> Page[AdminUserOut]:
    stmt = select(User).order_by(User.created_at.desc(), User.id)
    if q:
        stmt = stmt.where(
            User.email.icontains(q, autoescape=True)
            | User.display_name.icontains(q, autoescape=True)
        )
    return await _page(session, stmt, pg, AdminUserOut)


@router.patch(
    "/users/{user_id}", response_model=AdminUserOut, summary="Block, unblock, unlock or change role"
)
async def patch_user(
    user_id: uuid.UUID, data: UserPatch, request: Request, admin: AdminUser, session: SessionDep
) -> AdminUserOut:
    if user_id == admin.id and (data.role == Role.customer or data.is_active is False):
        raise Conflict("You can not demote or block yourself")
    u = await session.get(User, user_id)
    if u is None:
        raise NotFound("User not found")
    changes = data.model_dump(exclude_unset=True, exclude={"unlock"})
    for k, v in changes.items():
        setattr(u, k, v)
    if data.unlock:
        u.locked_until, u.failed_logins = None, 0
        changes["unlock"] = True
    audit(
        session,
        "admin.user_updated",
        actor_id=admin.id,
        entity="user",
        entity_id=u.id,
        payload={k: str(v) for k, v in changes.items()},
        ip=client_ip(request),
    )
    await session.commit()
    return AdminUserOut.model_validate(u)


@router.get("/audit", response_model=Page[AuditOut], summary="Security and admin events")
async def audit_log(
    admin: AdminUser,
    session: SessionDep,
    pg: PagingDep,
    action: Annotated[str | None, Query(max_length=60)] = None,
) -> Page[AuditOut]:
    stmt = select(AuditLog).order_by(AuditLog.id.desc())
    if action:
        stmt = stmt.where(AuditLog.action.startswith(action, autoescape=True))
    return await _page(session, stmt, pg, AuditOut)
