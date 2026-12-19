import uuid
from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request, status

from app.api.deps import CurrentUser, SessionDep
from app.schemas.catalog import ProductCard
from app.schemas.common import Page, Paging, paging
from app.schemas.shop import CartOut, CartQuantity, ReviewIn, ReviewOut, ReviewUpdate
from app.security.ratelimit import client_ip, rate_limit
from app.services import catalog, shop

router = APIRouter()
PagingDep = Annotated[Paging, Depends(paging)]
Slug = Annotated[str, Path(min_length=1, max_length=160)]


@router.get("/me/cart", response_model=CartOut, tags=["cart"], summary="My cart with totals")
async def get_cart(user: CurrentUser, session: SessionDep) -> CartOut:
    return await shop.cart(session, user)


@router.put(
    "/me/cart/{product_id}",
    response_model=CartOut,
    tags=["cart"],
    summary="Put a product in the cart or change quantity",
)
async def put_cart(
    product_id: uuid.UUID, data: CartQuantity, user: CurrentUser, session: SessionDep
) -> CartOut:
    return await shop.set_cart_item(session, user, product_id, data.quantity)


@router.delete(
    "/me/cart/{product_id}", response_model=CartOut, tags=["cart"], summary="Remove one product"
)
async def delete_cart_item(
    product_id: uuid.UUID, user: CurrentUser, session: SessionDep
) -> CartOut:
    return await shop.remove_cart_item(session, user, product_id)


@router.delete(
    "/me/cart", status_code=status.HTTP_204_NO_CONTENT, tags=["cart"], summary="Empty the cart"
)
async def clear_cart(user: CurrentUser, session: SessionDep) -> None:
    await shop.clear_cart(session, user)


@router.get(
    "/me/wishlist", response_model=list[ProductCard], tags=["wishlist"], summary="Saved for later"
)
async def get_wishlist(user: CurrentUser, session: SessionDep) -> list[ProductCard]:
    return await shop.wishlist(session, user)


@router.put(
    "/me/wishlist/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["wishlist"],
    summary="Save a product",
)
async def put_wish(product_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> None:
    await shop.add_wish(session, user, product_id)


@router.delete(
    "/me/wishlist/{product_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["wishlist"],
    summary="Forget a product",
)
async def delete_wish(product_id: uuid.UUID, user: CurrentUser, session: SessionDep) -> None:
    await shop.remove_wish(session, user, product_id)


@router.get(
    "/products/{slug}/reviews",
    response_model=Page[ReviewOut],
    tags=["reviews"],
    summary="Reviews, newest first",
)
async def list_reviews(slug: Slug, session: SessionDep, pg: PagingDep) -> Page[ReviewOut]:
    return await shop.reviews(session, await catalog.product_id_by_slug(session, slug), pg)


@router.post(
    "/products/{slug}/reviews",
    response_model=ReviewOut,
    status_code=status.HTTP_201_CREATED,
    tags=["reviews"],
    summary="Write a review, one per product",
    dependencies=[rate_limit("review", 10)],
)
async def create_review(
    slug: Slug, data: ReviewIn, user: CurrentUser, session: SessionDep
) -> ReviewOut:
    return await shop.add_review(
        session, user, await catalog.product_id_by_slug(session, slug), data
    )


@router.patch(
    "/reviews/{review_id}", response_model=ReviewOut, tags=["reviews"], summary="Edit my review"
)
async def edit_review(
    review_id: uuid.UUID, data: ReviewUpdate, user: CurrentUser, session: SessionDep
) -> ReviewOut:
    return await shop.update_review(session, user, review_id, data)


@router.delete(
    "/reviews/{review_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    tags=["reviews"],
    summary="Delete my review (admins can delete any, it is logged)",
)
async def remove_review(
    review_id: uuid.UUID, request: Request, user: CurrentUser, session: SessionDep
) -> None:
    await shop.delete_review(session, user, review_id, client_ip(request))
