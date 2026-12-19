"""Custom Shop on the server: the same rules as the page, but the price is ours

The browser sends option codes only. Price, lead time and every rule are checked here
again, on quote, on save and once more at checkout. A total sent by the client is never
read, so editing the request in devtools buys nothing
"""

from dataclasses import dataclass, field

from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.errors import Conflict, NotFound, Unprocessable
from app.models import Build, BuildModel, OptionGroup, OptionRule, OrderItem, RuleKind, User
from app.schemas.configurator import BuildCreate, BuildOut, ModelCard, ModelOut, QuoteLine, QuoteOut
from app.security.tokens import short_code


@dataclass
class Evaluated:
    model: BuildModel
    selections: dict[str, str]
    price_cents: int
    lead_days: int
    lines: list[QuoteLine] = field(default_factory=list)
    problems: list[str] = field(default_factory=list)

    @property
    def valid(self) -> bool:
        return not self.problems

    def out(self) -> QuoteOut:
        return QuoteOut(
            model=self.model.code,
            selections=self.selections,
            price_cents=self.price_cents,
            lead_days=self.lead_days,
            lines=self.lines,
            valid=self.valid,
            problems=self.problems,
        )


def _full(stmt):
    return stmt.options(
        selectinload(BuildModel.groups).selectinload(OptionGroup.options),
        selectinload(BuildModel.rules),
    )


async def list_models(session: AsyncSession) -> list[ModelCard]:
    rows = await session.scalars(
        select(BuildModel)
        .where(BuildModel.is_active.is_(True))
        .order_by(BuildModel.base_price_cents.desc())
    )
    return [ModelCard.model_validate(m) for m in rows]


async def get_model(session: AsyncSession, code: str) -> BuildModel:
    model = await session.scalar(
        _full(select(BuildModel).where(BuildModel.code == code, BuildModel.is_active.is_(True)))
    )
    if model is None:
        raise NotFound("No such model in the Custom Shop")
    return model


def model_out(model: BuildModel) -> ModelOut:
    return ModelOut.model_validate(model)


def blocked_by(
    model: BuildModel, sel: dict[str, str], group: str, option: str
) -> OptionRule | None:
    for r in model.rules:
        if sel.get(r.group_code) != r.option_code or r.target_group_code != group:
            continue
        if r.kind == RuleKind.requires and option != r.target_option_code:
            return r
        if r.kind == RuleKind.excludes and option == r.target_option_code:
            return r
    return None


def evaluate(model: BuildModel, selections: dict[str, str]) -> Evaluated:
    problems: list[str] = []
    known = {g.code for g in model.groups}
    problems += [f"Unknown option group: {g}" for g in selections if g not in known]

    sel: dict[str, str] = {}
    lines: list[QuoteLine] = []
    price, days = model.base_price_cents, model.base_lead_days
    for g in model.groups:
        options = {o.code: o for o in g.options}
        default = next((o for o in g.options if o.is_default), g.options[0])
        code = selections.get(g.code, default.code)
        opt = options.get(code)
        if opt is None:
            problems.append(f"{g.name}: no option '{code}'")
            opt = default
        sel[g.code] = opt.code
        price += opt.price_delta_cents
        days += opt.lead_delta_days
        lines.append(
            QuoteLine(
                group=g.code,
                group_name=g.name,
                option=opt.code,
                option_name=opt.name,
                price_delta_cents=opt.price_delta_cents,
                lead_delta_days=opt.lead_delta_days,
            )
        )

    for g in model.groups:
        rule = blocked_by(model, sel, g.code, sel[g.code])
        if rule and rule.message not in problems:
            problems.append(rule.message)

    return Evaluated(model, sel, price, days, lines, problems)


async def quote(session: AsyncSession, model_code: str, selections: dict[str, str]) -> QuoteOut:
    return evaluate(await get_model(session, model_code), selections).out()


def build_out(build: Build) -> BuildOut:
    now = evaluate(build.model, build.selections)
    return BuildOut(
        share_code=build.share_code,
        model=build.model.code,
        model_name=build.model.name,
        title=build.title,
        selections=build.selections,
        price_cents=build.price_cents,
        lead_days=build.lead_days,
        current_price_cents=now.price_cents,
        still_buildable=now.valid,
        created_at=build.created_at,
    )


async def save_build(session: AsyncSession, data: BuildCreate, user: User | None) -> BuildOut:
    model = await get_model(session, data.model)
    ev = evaluate(model, data.selections)
    if not ev.valid:
        raise Unprocessable("This combination can not be built: " + "; ".join(ev.problems))
    for _ in range(5):
        build = Build(
            model_id=model.id,
            user_id=user.id if user else None,
            share_code=short_code(8),
            selections=ev.selections,
            price_cents=ev.price_cents,
            lead_days=ev.lead_days,
            title=data.title,
        )
        session.add(build)
        try:
            await session.commit()
        except IntegrityError:  # share code collision, one in a trillion, try again
            await session.rollback()
            continue
        build.model = model
        return build_out(build)
    raise Conflict("Could not save the build, try again")


async def _load_build(session: AsyncSession, **where) -> Build | None:
    return await session.scalar(
        select(Build)
        .filter_by(**where)
        .options(
            selectinload(Build.model)
            .selectinload(BuildModel.groups)
            .selectinload(OptionGroup.options),
            selectinload(Build.model).selectinload(BuildModel.rules),
        )
    )


async def get_build(session: AsyncSession, share_code: str) -> Build:
    build = await _load_build(session, share_code=share_code)
    if build is None:
        raise NotFound("Build not found")
    return build


async def my_builds(session: AsyncSession, user: User) -> list[BuildOut]:
    rows = await session.scalars(
        select(Build)
        .where(Build.user_id == user.id)
        .order_by(Build.created_at.desc())
        .options(
            selectinload(Build.model)
            .selectinload(BuildModel.groups)
            .selectinload(OptionGroup.options),
            selectinload(Build.model).selectinload(BuildModel.rules),
        )
        .limit(100)
    )
    return [build_out(b) for b in rows]


async def claim_build(session: AsyncSession, share_code: str, user: User) -> BuildOut:
    """A build saved before signing in becomes yours. Someone else's stays theirs"""
    build = await get_build(session, share_code)
    if build.user_id is None:
        build.user_id = user.id
        await session.commit()
    elif build.user_id != user.id:
        raise NotFound("Build not found")
    return build_out(build)


async def delete_build(session: AsyncSession, share_code: str, user: User) -> None:
    build = await session.scalar(
        select(Build).where(Build.share_code == share_code, Build.user_id == user.id)
    )
    if build is None:
        raise NotFound("Build not found")
    ordered = await session.scalar(select(func.count()).where(OrderItem.build_id == build.id))
    if ordered:
        raise Conflict("This build is part of an order and stays for the record")
    await session.delete(build)
    await session.commit()
