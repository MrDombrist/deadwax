from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query

from app.api.deps import SessionDep
from app.models import Grade, ProductKind
from app.schemas.catalog import (
    ArtistOut,
    GenreCount,
    ProductCard,
    ProductDetail,
    SearchHit,
    Sort,
    Suggestion,
)
from app.schemas.common import Page, Paging, paging
from app.security.ratelimit import rate_limit
from app.services import catalog as svc

router = APIRouter(tags=["catalog"])
PagingDep = Annotated[Paging, Depends(paging)]
Slug = Annotated[str, Path(min_length=1, max_length=160)]


@router.get(
    "/products", response_model=Page[ProductCard], summary="Browse the catalog with filters"
)
async def list_products(
    session: SessionDep,
    pg: PagingDep,
    kind: ProductKind | None = None,
    genre: Annotated[str | None, Query(max_length=40)] = None,
    artist: Annotated[str | None, Query(max_length=120, description="artist slug")] = None,
    min_price: Annotated[int | None, Query(ge=0)] = None,
    max_price: Annotated[int | None, Query(ge=0)] = None,
    year_from: Annotated[int | None, Query(ge=1900, le=2100)] = None,
    year_to: Annotated[int | None, Query(ge=1900, le=2100)] = None,
    min_grade: Annotated[Grade | None, Query(description="this grade or better")] = None,
    in_stock: bool = False,
    sort: Sort = Sort.newest,
) -> Page[ProductCard]:
    return await svc.list_products(
        session,
        pg,
        kind=kind,
        genre=genre,
        artist=artist,
        min_price=min_price,
        max_price=max_price,
        year_from=year_from,
        year_to=year_to,
        min_grade=min_grade,
        in_stock=in_stock,
        sort=sort,
    )


@router.get(
    "/products/{slug}", response_model=ProductDetail, summary="One product with tracks and rating"
)
async def get_product(slug: Slug, session: SessionDep) -> ProductDetail:
    return await svc.get_product(session, slug)


@router.get(
    "/products/{slug}/related",
    response_model=list[ProductCard],
    summary="More from the artist and genre",
)
async def related(slug: Slug, session: SessionDep) -> list[ProductCard]:
    return await svc.related(session, slug)


@router.get(
    "/search",
    response_model=list[SearchHit],
    summary="Full text search with typo tolerance",
    dependencies=[rate_limit("search", 60)],
)
async def search(
    session: SessionDep,
    q: Annotated[str, Query(min_length=1, max_length=120)],
    kind: ProductKind | None = None,
    limit: Annotated[int, Query(ge=1, le=50)] = 20,
) -> list[SearchHit]:
    return await svc.search(session, q, kind, limit)


@router.get(
    "/search/suggest",
    response_model=list[Suggestion],
    summary="Typeahead for the search box",
    dependencies=[rate_limit("suggest", 120)],
)
async def suggest(
    session: SessionDep, q: Annotated[str, Query(min_length=1, max_length=60)]
) -> list[Suggestion]:
    return await svc.suggest(session, q)


@router.get("/genres", response_model=list[GenreCount], summary="Genres with product counts")
async def genres(session: SessionDep) -> list[GenreCount]:
    return await svc.genres(session)


@router.get("/artists", response_model=Page[ArtistOut], summary="Artists A to Z")
async def artists(
    session: SessionDep, pg: PagingDep, q: Annotated[str | None, Query(max_length=60)] = None
) -> Page[ArtistOut]:
    return await svc.artists(session, pg, q)


@router.get("/artists/{slug}", summary="Artist with every record we have")
async def artist(slug: Slug, session: SessionDep) -> dict:
    a, records = await svc.artist(session, slug)
    return {"artist": a, "records": records}
