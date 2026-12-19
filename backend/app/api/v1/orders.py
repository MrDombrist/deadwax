import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Request, status

from app.api.deps import CurrentUser, SessionDep
from app.models import OrderStatus
from app.schemas.common import Page, Paging, paging
from app.schemas.shop import OrderCard, OrderCreate, OrderOut
from app.security.ratelimit import client_ip, rate_limit
from app.services import orders as svc

router = APIRouter(prefix="/orders", tags=["orders"])


@router.post(
    "",
    response_model=OrderOut,
    status_code=status.HTTP_201_CREATED,
    summary="Checkout: the cart and saved builds become an order",
    dependencies=[rate_limit("checkout", 10)],
)
async def create_order(
    data: OrderCreate, request: Request, user: CurrentUser, session: SessionDep
) -> OrderOut:
    return await svc.checkout(session, user, data, client_ip(request))


@router.get("", response_model=Page[OrderCard], summary="My orders")
async def my_orders(
    user: CurrentUser, session: SessionDep, pg: Annotated[Paging, Depends(paging)]
) -> Page[OrderCard]:
    return await svc.my_orders(session, user, pg)


@router.get("/{order_id}", response_model=OrderOut, summary="One of my orders")
async def get_order(order_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> OrderOut:
    return await svc.get_order(session, order_id, user)


@router.post(
    "/{order_id}/pay",
    response_model=OrderOut,
    summary="Demo payment: marks a pending order as paid, no real money moves",
)
async def pay(
    order_id: uuid.UUID, request: Request, user: CurrentUser, session: SessionDep
) -> OrderOut:
    return await svc.customer_action(session, order_id, OrderStatus.paid, user, client_ip(request))


@router.post(
    "/{order_id}/cancel",
    response_model=OrderOut,
    summary="Cancel before production, stock goes back",
)
async def cancel(
    order_id: uuid.UUID, request: Request, user: CurrentUser, session: SessionDep
) -> OrderOut:
    return await svc.customer_action(
        session, order_id, OrderStatus.cancelled, user, client_ip(request)
    )
