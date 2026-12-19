from typing import Annotated

from fastapi import APIRouter, Path, status

from app.api.deps import CurrentUser, OptionalUser, SessionDep
from app.schemas.configurator import BuildCreate, BuildOut, ModelCard, ModelOut, QuoteIn, QuoteOut
from app.security.ratelimit import rate_limit
from app.services import configurator as svc

router = APIRouter(prefix="/configurator", tags=["configurator"])
ModelCode = Annotated[str, Path(pattern=r"^[a-z0-9-]{1,40}$")]
ShareCode = Annotated[str, Path(pattern=r"^[A-Za-z0-9]{8}$")]


@router.get("/models", response_model=list[ModelCard], summary="What the Custom Shop builds")
async def models(session: SessionDep) -> list[ModelCard]:
    return await svc.list_models(session)


@router.get(
    "/models/{code}",
    response_model=ModelOut,
    summary="Every option group, option and rule of a model",
)
async def model(code: ModelCode, session: SessionDep) -> ModelOut:
    return svc.model_out(await svc.get_model(session, code))


@router.post(
    "/quote",
    response_model=QuoteOut,
    summary="Price and lead time of a combination, counted by the server",
    dependencies=[rate_limit("quote", 120)],
)
async def quote(data: QuoteIn, session: SessionDep) -> QuoteOut:
    return await svc.quote(session, data.model, data.selections)


@router.post(
    "/builds",
    response_model=BuildOut,
    status_code=status.HTTP_201_CREATED,
    summary="Save a build and get a share code, works without an account",
    dependencies=[rate_limit("builds", 30)],
)
async def save(data: BuildCreate, session: SessionDep, user: OptionalUser) -> BuildOut:
    return await svc.save_build(session, data, user)


@router.get("/builds/{share_code}", response_model=BuildOut, summary="Open a shared build")
async def shared(share_code: ShareCode, session: SessionDep) -> BuildOut:
    return svc.build_out(await svc.get_build(session, share_code))


@router.get("/me/builds", response_model=list[BuildOut], summary="My saved builds")
async def mine(user: CurrentUser, session: SessionDep) -> list[BuildOut]:
    return await svc.my_builds(session, user)


@router.post(
    "/builds/{share_code}/claim",
    response_model=BuildOut,
    summary="Keep a build saved before sign in",
)
async def claim(share_code: ShareCode, user: CurrentUser, session: SessionDep) -> BuildOut:
    return await svc.claim_build(session, share_code, user)


@router.delete(
    "/builds/{share_code}", status_code=status.HTTP_204_NO_CONTENT, summary="Delete my build"
)
async def delete(share_code: ShareCode, user: CurrentUser, session: SessionDep) -> None:
    await svc.delete_build(session, share_code, user)
