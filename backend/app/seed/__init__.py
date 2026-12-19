"""Demo data: real albums from MusicBrainz (covers from the Cover Art Archive),
Custom Shop catalog, a few pieces of hardware and reviews by made up listeners.
Safe to run again, it updates what is there and adds what is missing"""

import hashlib
import json
import secrets
from pathlib import Path

from slugify import slugify
from sqlalchemy import delete, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models import (
    Artist,
    BuildKind,
    BuildModel,
    Genre,
    Grade,
    Option,
    OptionGroup,
    OptionRule,
    Product,
    ProductKind,
    RecordDetails,
    Review,
    RuleKind,
    User,
)
from app.security.passwords import hash_password

HERE = Path(__file__).parent

HARDWARE = [
    (
        "TT-BELT-01",
        ProductKind.turntable,
        "Deadwax Belt One",
        "Belt drive, acrylic platter",
        42000,
        6,
        {"drive": "belt", "speeds": [33, 45], "model3d": "turntable-belt"},
    ),
    (
        "TT-DD-01",
        ProductKind.turntable,
        "Deadwax Direct",
        "Direct drive, quartz lock",
        68000,
        4,
        {"drive": "direct", "speeds": [33, 45, 78], "model3d": "turntable-direct"},
    ),
    (
        "TT-DD-PRO",
        ProductKind.turntable,
        "Deadwax Direct Pro",
        "Heavy chassis, studio reference",
        90000,
        2,
        {"drive": "direct", "speeds": [33, 45, 78], "model3d": "turntable-hero"},
    ),
    (
        "GT-SC-01",
        ProductKind.guitar,
        "Single-cut Standard",
        "Mahogany, two humbuckers",
        121000,
        2,
        {"body": "singlecut", "model3d": "electric-singlecut"},
    ),
    (
        "GT-OF-01",
        ProductKind.guitar,
        "Offset Classic",
        "Alder, three single coils, tremolo",
        118000,
        3,
        {"body": "offset", "model3d": "electric-offset"},
    ),
    (
        "GT-DC-01",
        ProductKind.guitar,
        "Double-cut Junior",
        "Thin horns, two humbuckers",
        99000,
        1,
        {"body": "doublecut", "model3d": "electric-doublecut"},
    ),
    (
        "AC-DN-01",
        ProductKind.guitar,
        "Dreadnought Spruce",
        "Solid spruce top, big low end",
        82000,
        3,
        {"body": "dreadnought", "model3d": "acoustic-dreadnought"},
    ),
    (
        "AC-CN-01",
        ProductKind.guitar,
        "Concert Cedar",
        "Small body, warm and quiet",
        69000,
        0,
        {"body": "concert", "model3d": "acoustic-concert"},
    ),
]

LISTENERS = ["Mira K.", "Theo B.", "Sam O."]
REVIEW_LINES = [
    (5, "Arrived flat and clean, plays quieter than my old copy"),
    (5, "Grading was honest, if anything a bit strict. Will order again"),
    (4, "Great pressing, sleeve has a small ring wear as described"),
    (4, "Packed like it was going to the moon. Sounds warm"),
    (5, "The low end on this pressing is something else"),
]


def _n(seed: str, mod: int) -> int:
    """Stable pseudo random number from a string, same result on every run"""
    return int(hashlib.sha256(seed.encode()).hexdigest()[:8], 16) % mod


async def _get_or_create(session: AsyncSession, model, defaults: dict | None = None, **key):
    obj = await session.scalar(select(model).filter_by(**key))
    if obj is None:
        obj = model(**key, **(defaults or {}))
        session.add(obj)
        await session.flush()
    return obj


async def seed_configurator(session: AsyncSession) -> int:
    data = json.loads((HERE / "configurator.json").read_text(encoding="utf-8"))
    for m in data["models"]:
        model = await session.scalar(select(BuildModel).where(BuildModel.code == m["code"]))
        if model is None:
            model = BuildModel(code=m["code"])
            session.add(model)
        model.kind = BuildKind(m["kind"])
        model.name = m["name"]
        model.description = m.get("description")
        model.base_price_cents = m["base_price_cents"]
        model.base_lead_days = m["base_lead_days"]
        model.is_active = True
        await session.flush()
        # groups and rules are replaced as a whole, saved builds keep their own copy of codes
        await session.execute(delete(OptionGroup).where(OptionGroup.model_id == model.id))
        await session.execute(delete(OptionRule).where(OptionRule.model_id == model.id))
        for gi, g in enumerate(m["groups"]):
            group = OptionGroup(model_id=model.id, code=g["code"], name=g["name"], position=gi)
            session.add(group)
            await session.flush()
            for oi, o in enumerate(g["options"]):
                session.add(
                    Option(
                        group_id=group.id,
                        code=o["code"],
                        name=o["name"],
                        description=o.get("description"),
                        price_delta_cents=o["price_delta_cents"],
                        lead_delta_days=o["lead_delta_days"],
                        is_default=bool(o.get("is_default")),
                        position=oi,
                        viewer=o.get("viewer", {}),
                    )
                )
        for r in m["rules"]:
            session.add(
                OptionRule(
                    model_id=model.id,
                    kind=RuleKind(r["kind"]),
                    **{
                        k: r[k]
                        for k in (
                            "group_code",
                            "option_code",
                            "target_group_code",
                            "target_option_code",
                            "message",
                        )
                    },
                )
            )
    await session.flush()
    return len(data["models"])


async def seed_records(session: AsyncSession) -> list[Product]:
    rows = json.loads((HERE / "records.json").read_text(encoding="utf-8"))
    grades = [Grade.M, Grade.NM, Grade.NM, Grade.VGp, Grade.VGp, Grade.VG]
    products = []
    for i, r in enumerate(rows, start=1):
        genre = await _get_or_create(
            session, Genre, {"name": r["genre"].replace("-", " ").title()}, slug=r["genre"]
        )
        artist = await _get_or_create(
            session, Artist, {"name": r["artist"]}, slug=slugify(r["artist"])
        )
        sku = f"LP-{i:04d}"
        p = await session.scalar(
            select(Product)
            .where(Product.sku == sku)
            .options(selectinload(Product.record), selectinload(Product.genres))
        )
        grade = grades[_n(r["mbid"], len(grades))]
        price = 2490 + _n(r["mbid"] + "p", 36) * 100 + (1500 if grade == Grade.M else 0)
        if p is None:
            p = Product(sku=sku, kind=ProductKind.record, stock=_n(r["mbid"] + "s", 5))
            session.add(p)
        p.slug = slugify(f"{r['artist']} {r['title']}", max_length=160)
        p.title = r["title"]
        p.subtitle = r["artist"]
        p.description = (
            f"{r['title']} by {r['artist']}, first released in {r['year']}. "
            f"Media graded {grade.value}, cleaned on a vacuum machine "
            "and play tested before it ships"
        )
        p.price_cents = price
        p.image_url = r["cover_url"]
        p.search_text = f"{r['artist']} {genre.name} {r['year']}"
        p.genres = [genre]
        if p.record is None:
            p.record = RecordDetails(artist_id=artist.id, media_grade=grade, sleeve_grade=grade)
        p.record.artist_id = artist.id
        p.record.year = r["year"]
        p.record.mbid = r["mbid"]
        p.record.weight_g = 180 if _n(r["mbid"] + "w", 2) else 140
        products.append(p)
    await session.flush()
    return products


async def seed_hardware(session: AsyncSession) -> None:
    for sku, kind, title, subtitle, price, stock, specs in HARDWARE:
        p = await session.scalar(select(Product).where(Product.sku == sku))
        if p is None:
            p = Product(sku=sku, kind=kind, stock=stock)
            session.add(p)
        p.slug = slugify(f"{title} {sku}", max_length=160)
        p.title, p.subtitle, p.price_cents, p.specs = title, subtitle, price, specs
        # studio render of the same model the builder shows, lives in frontend/public/products
        p.image_url = f"/products/{specs['model3d']}.webp"
        p.description = f"{title}. {subtitle}. Set up and tested in our workshop before shipping"
        p.search_text = f"{kind.value} {' '.join(str(v) for v in specs.values())}"
    await session.flush()


async def seed_reviews(session: AsyncSession, records: list[Product]) -> None:
    people = []
    for name in LISTENERS:
        email = f"{slugify(name, separator='.')}@listeners.deadwax.invalid"
        # random password nobody knows: these accounts exist only to sign reviews
        people.append(
            await _get_or_create(
                session,
                User,
                {"display_name": name, "password_hash": hash_password(secrets.token_urlsafe(24))},
                email=email,
            )
        )
    for p in records[:12]:
        for u in people:
            if _n(f"{p.sku}{u.email}", 3) == 0:
                continue
            exists = await session.scalar(
                select(Review.id).where(Review.user_id == u.id, Review.product_id == p.id)
            )
            if not exists:
                rating, body = REVIEW_LINES[_n(p.sku + u.email, len(REVIEW_LINES))]
                session.add(Review(user_id=u.id, product_id=p.id, rating=rating, body=body))
    await session.flush()


async def run(session: AsyncSession) -> dict:
    models = await seed_configurator(session)
    records = await seed_records(session)
    await seed_hardware(session)
    await seed_reviews(session, records)
    await session.commit()
    return {"build_models": models, "records": len(records), "hardware": len(HARDWARE)}
