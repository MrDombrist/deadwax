"""Catalog reads and full text search

Search runs fully inside Postgres:
- websearch_to_tsquery understands what people type: quotes, OR, -minus
- pg_trgm similarity forgives typos ("kendrik lamr" still finds Kendrick Lamar)
User text only ever goes in as a bound parameter, never into the SQL string
"""

import re
import uuid

from sqlalchemy import Select, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import get_settings
from app.core.errors import NotFound
from app.models import (
    Artist,
    Genre,
    Grade,
    Product,
    ProductKind,
    RecordDetails,
    Review,
    product_genres,
)
from app.schemas.catalog import (
    ArtistDetail,
    ArtistOut,
    GenreCount,
    GenreOut,
    ProductCard,
    ProductDetail,
    RecordOut,
    SearchHit,
    Sort,
    Suggestion,
    TrackOut,
)
from app.schemas.common import Page, Paging

GRADE_ORDER = [Grade.M, Grade.NM, Grade.VGp, Grade.VG, Grade.Gp, Grade.G]

# sort keys come from this allowlist only, never from the raw query string
SORTS = {
    Sort.newest: (Product.created_at.desc(), Product.id),
    Sort.price_asc: (Product.price_cents.asc(), Product.id),
    Sort.price_desc: (Product.price_cents.desc(), Product.id),
    Sort.title: (Product.title.asc(), Product.id),
}

_card_load = (selectinload(Product.record).selectinload(RecordDetails.artist),)


def card(p: Product) -> ProductCard:
    rec = p.record
    return ProductCard(
        id=p.id,
        slug=p.slug,
        kind=p.kind,
        title=p.title,
        subtitle=p.subtitle,
        price_cents=p.price_cents,
        image_url=p.image_url,
        in_stock=p.stock > 0,
        artist=rec.artist.name if rec else None,
        year=rec.year if rec else None,
        grade=rec.media_grade if rec else None,
    )


async def _page(session: AsyncSession, stmt: Select, paging: Paging) -> tuple[list, int]:
    total = await session.scalar(select(func.count()).select_from(stmt.order_by(None).subquery()))
    rows = (await session.scalars(stmt.offset(paging.offset).limit(paging.size))).all()
    return list(rows), total or 0


async def list_products(
    session: AsyncSession,
    paging: Paging,
    *,
    kind: ProductKind | None = None,
    genre: str | None = None,
    artist: str | None = None,
    min_price: int | None = None,
    max_price: int | None = None,
    year_from: int | None = None,
    year_to: int | None = None,
    min_grade: Grade | None = None,
    in_stock: bool = False,
    sort: Sort = Sort.newest,
) -> Page[ProductCard]:
    stmt = select(Product).where(Product.is_published.is_(True)).options(*_card_load)
    if kind:
        stmt = stmt.where(Product.kind == kind)
    if genre:
        stmt = stmt.where(Product.genres.any(Genre.slug == genre))
    if artist:
        stmt = stmt.where(Product.record.has(RecordDetails.artist.has(Artist.slug == artist)))
    if min_price is not None:
        stmt = stmt.where(Product.price_cents >= min_price)
    if max_price is not None:
        stmt = stmt.where(Product.price_cents <= max_price)
    if year_from is not None:
        stmt = stmt.where(Product.record.has(RecordDetails.year >= year_from))
    if year_to is not None:
        stmt = stmt.where(Product.record.has(RecordDetails.year <= year_to))
    if min_grade is not None:
        allowed = GRADE_ORDER[: GRADE_ORDER.index(min_grade) + 1]
        stmt = stmt.where(Product.record.has(RecordDetails.media_grade.in_(allowed)))
    if in_stock:
        stmt = stmt.where(Product.stock > 0)

    if sort == Sort.year:
        stmt = stmt.outerjoin(RecordDetails).order_by(
            RecordDetails.year.desc().nulls_last(), Product.id
        )
    else:
        stmt = stmt.order_by(*SORTS[sort])

    rows, total = await _page(session, stmt, paging)
    return Page(items=[card(p) for p in rows], total=total, page=paging.page, size=paging.size)


async def get_product(session: AsyncSession, slug: str) -> ProductDetail:
    p = await session.scalar(
        select(Product)
        .where(Product.slug == slug, Product.is_published.is_(True))
        .options(
            selectinload(Product.genres),
            selectinload(Product.record).selectinload(RecordDetails.artist),
            selectinload(Product.record).selectinload(RecordDetails.label),
            selectinload(Product.record).selectinload(RecordDetails.tracks),
        )
    )
    if p is None:
        raise NotFound("Product not found")
    avg, count = (
        await session.execute(
            select(func.avg(Review.rating), func.count(Review.id)).where(Review.product_id == p.id)
        )
    ).one()
    rec = p.record
    return ProductDetail(
        **card(p).model_dump(),
        sku=p.sku,
        description=p.description,
        stock=p.stock,
        specs=p.specs,
        genres=[GenreOut.model_validate(g) for g in p.genres],
        record=RecordOut(
            artist=ArtistOut.model_validate(rec.artist),
            label=rec.label.name if rec.label else None,
            year=rec.year,
            format=rec.format,
            discs=rec.discs,
            rpm=rec.rpm,
            weight_g=rec.weight_g,
            media_grade=rec.media_grade,
            sleeve_grade=rec.sleeve_grade,
            pressing_country=rec.pressing_country,
            is_first_press=rec.is_first_press,
            tracks=[TrackOut.model_validate(t) for t in rec.tracks],
        )
        if rec
        else None,
        rating=round(float(avg), 2) if avg is not None else None,
        reviews=count,
        created_at=p.created_at,
    )


async def related(session: AsyncSession, slug: str, limit: int = 8) -> list[ProductCard]:
    """Same artist first, then same genre, never the product itself"""
    p = await session.scalar(
        select(Product)
        .where(Product.slug == slug)
        .options(selectinload(Product.genres), *_card_load)
    )
    if p is None:
        raise NotFound("Product not found")
    conds = [Product.kind == p.kind]
    order = []
    if p.record:
        same_artist = Product.record.has(RecordDetails.artist_id == p.record.artist_id)
        conds.append(same_artist)
        order.append(same_artist.desc())
    if p.genres:
        same_genre = Product.genres.any(Genre.id.in_([g.id for g in p.genres]))
        conds.append(same_genre)
        order.append(same_genre.desc())
    rows = await session.scalars(
        select(Product)
        .where(Product.is_published.is_(True), Product.id != p.id, or_(*conds))
        .options(*_card_load)
        .order_by(*order, (Product.stock > 0).desc(), Product.created_at.desc())
        .limit(limit)
    )
    return [card(x) for x in rows]


async def _search_timeout(session: AsyncSession) -> None:
    # local to this transaction: a heavy query gives up instead of eating the database
    await session.execute(
        select(func.set_config("statement_timeout", str(get_settings().search_timeout_ms), True))
    )


async def search(
    session: AsyncSession, q: str, kind: ProductKind | None, limit: int
) -> list[SearchHit]:
    q = q.strip()[:120]
    if len(q) < 2:
        return []
    await _search_timeout(session)
    ts = func.websearch_to_tsquery("simple", q)
    sim = func.similarity(Product.title, q)
    wsim = func.word_similarity(q, Product.search_text)
    score = (func.ts_rank(Product.search_vector, ts) * 2 + sim + wsim * 0.5).label("score")
    stmt = (
        select(Product, score)
        .where(
            Product.is_published.is_(True),
            or_(Product.search_vector.op("@@")(ts), sim > 0.25, wsim > 0.5),
        )
        .options(*_card_load)
        .order_by(score.desc(), Product.id)
        .limit(limit)
    )
    if kind:
        stmt = stmt.where(Product.kind == kind)
    rows = (await session.execute(stmt)).all()
    return [SearchHit(**card(p).model_dump(), score=round(float(s), 4)) for p, s in rows]


_WORD = re.compile(r"[^\W_]+", re.UNICODE)


async def suggest(session: AsyncSession, q: str, limit: int = 6) -> list[Suggestion]:
    """Typeahead: every word as a prefix. Words are letters and digits only, so the
    tsquery we build can not contain operators, and it still goes in as a parameter"""
    words = _WORD.findall(q.lower()[:60])[:5]
    if not words:
        return []
    await _search_timeout(session)
    ts = func.to_tsquery("simple", " & ".join(f"{w}:*" for w in words))
    products = await session.execute(
        select(Product.slug, Product.title)
        .where(Product.is_published.is_(True), Product.search_vector.op("@@")(ts))
        .order_by(func.ts_rank(Product.search_vector, ts).desc(), Product.title)
        .limit(limit)
    )
    phrase = " ".join(words)
    artists = await session.execute(
        select(Artist.slug, Artist.name)
        .where(
            or_(
                func.lower(Artist.name).startswith(phrase, autoescape=True),
                func.similarity(Artist.name, phrase) > 0.35,
            )
        )
        .order_by(func.similarity(Artist.name, phrase).desc())
        .limit(3)
    )
    out = [Suggestion(type="artist", slug=s, label=n) for s, n in artists]
    out += [Suggestion(type="product", slug=s, label=t) for s, t in products]
    return out[:limit]


async def genres(session: AsyncSession) -> list[GenreCount]:
    rows = await session.execute(
        select(Genre.slug, Genre.name, func.count(Product.id))
        .select_from(Genre)
        .outerjoin(product_genres, product_genres.c.genre_id == Genre.id)
        .outerjoin(
            Product, (Product.id == product_genres.c.product_id) & Product.is_published.is_(True)
        )
        .group_by(Genre.id)
        .order_by(func.count(Product.id).desc(), Genre.name)
    )
    return [GenreCount(slug=s, name=n, products=c) for s, n, c in rows]


async def artists(session: AsyncSession, paging: Paging, q: str | None) -> Page[ArtistOut]:
    stmt = select(Artist).order_by(Artist.name)
    if q:
        stmt = stmt.where(Artist.name.icontains(q.strip()[:60], autoescape=True))
    rows, total = await _page(session, stmt, paging)
    return Page(
        items=[ArtistOut.model_validate(a) for a in rows],
        total=total,
        page=paging.page,
        size=paging.size,
    )


async def artist(session: AsyncSession, slug: str) -> tuple[ArtistDetail, list[ProductCard]]:
    a = await session.scalar(select(Artist).where(Artist.slug == slug))
    if a is None:
        raise NotFound("Artist not found")
    rows = await session.scalars(
        select(Product)
        .where(Product.is_published.is_(True), Product.record.has(RecordDetails.artist_id == a.id))
        .options(*_card_load)
        .order_by(Product.created_at.desc())
    )
    return ArtistDetail.model_validate(a), [card(p) for p in rows]


async def product_id_by_slug(session: AsyncSession, slug: str) -> uuid.UUID:
    pid = await session.scalar(
        select(Product.id).where(Product.slug == slug, Product.is_published.is_(True))
    )
    if pid is None:
        raise NotFound("Product not found")
    return pid
