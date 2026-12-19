from fastapi import APIRouter, Request, Response, status

from app.api.deps import CurrentUser, SessionDep
from app.api.v1.auth import _clear_refresh
from app.schemas.auth import AccountDelete, PasswordChange, ProfileUpdate, UserOut
from app.security.ratelimit import client_ip, rate_limit
from app.services import auth as svc

router = APIRouter(prefix="/me", tags=["me"])


@router.get("", response_model=UserOut, summary="Who am I")
async def me(user: CurrentUser) -> UserOut:
    return UserOut.model_validate(user)


@router.patch("", response_model=UserOut, summary="Change display name")
async def update_me(data: ProfileUpdate, user: CurrentUser, session: SessionDep) -> UserOut:
    user.display_name = data.display_name
    await session.commit()
    return UserOut.model_validate(user)


@router.post(
    "/password",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Change password, every session is signed out",
    dependencies=[rate_limit("password", 10)],
)
async def change_password(
    data: PasswordChange,
    request: Request,
    response: Response,
    user: CurrentUser,
    session: SessionDep,
) -> None:
    await svc.change_password(
        session, user, data.current_password, data.new_password, client_ip(request)
    )
    _clear_refresh(response)


@router.delete(
    "",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Delete my account (anonymized, orders stay for accounting)",
    dependencies=[rate_limit("password", 10)],
)
async def delete_me(
    data: AccountDelete,
    request: Request,
    response: Response,
    user: CurrentUser,
    session: SessionDep,
) -> None:
    await svc.delete_account(session, user, data.password, client_ip(request))
    _clear_refresh(response)
