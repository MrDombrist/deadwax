from typing import Annotated

from fastapi import APIRouter, Cookie, Request, Response, status
from fastapi.responses import JSONResponse

from app.api.deps import CurrentUser, SessionDep
from app.core.config import get_settings
from app.core.errors import Unauthorized
from app.schemas.auth import LoginIn, RegisterIn, SessionOut, UserOut
from app.security.ratelimit import client_ip, rate_limit
from app.services import auth as svc

settings = get_settings()
router = APIRouter(
    prefix="/auth",
    tags=["auth"],
    dependencies=[rate_limit("auth", settings.auth_rate_limit_per_min)],
)
COOKIE_PATH = f"{settings.api_prefix}/auth"
RefreshCookie = Annotated[str | None, Cookie(alias=settings.refresh_cookie_name)]


def _set_refresh(response: Response, raw: str) -> None:
    # HttpOnly: scripts can not read it. Strict + narrow path: other sites can not send it
    response.set_cookie(
        settings.refresh_cookie_name,
        raw,
        max_age=settings.refresh_token_ttl_days * 86400,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


def _clear_refresh(response: Response) -> None:
    response.delete_cookie(
        settings.refresh_cookie_name,
        path=COOKIE_PATH,
        httponly=True,
        secure=settings.cookie_secure,
        samesite="strict",
    )


def _session_out(response: Response, issued: svc.Issued) -> SessionOut:
    _set_refresh(response, issued.refresh_token)
    return SessionOut(
        access_token=issued.access_token,
        expires_in=issued.expires_in,
        user=UserOut.model_validate(issued.user),
    )


@router.post(
    "/register",
    response_model=SessionOut,
    status_code=status.HTTP_201_CREATED,
    summary="Create an account and sign in",
)
async def register(data: RegisterIn, request: Request, response: Response, session: SessionDep):
    ip = client_ip(request)
    await svc.register(session, data, ip)
    issued = await svc.login(
        session, data.email, data.password, ip, request.headers.get("user-agent")
    )
    return _session_out(response, issued)


@router.post(
    "/login",
    response_model=SessionOut,
    summary="Sign in, get an access token and a refresh cookie",
    responses={401: {"description": "Wrong email or password"}, 429: {"description": "Locked"}},
)
async def login(data: LoginIn, request: Request, response: Response, session: SessionDep):
    issued = await svc.login(
        session, data.email, data.password, client_ip(request), request.headers.get("user-agent")
    )
    return _session_out(response, issued)


@router.post(
    "/refresh",
    response_model=SessionOut,
    summary="Swap the refresh cookie for a new access token, the cookie rotates",
)
async def refresh(
    request: Request, response: Response, session: SessionDep, token: RefreshCookie = None
):
    try:
        issued = await svc.refresh(
            session, token, client_ip(request), request.headers.get("user-agent")
        )
    except Unauthorized as e:
        # a dead cookie is dropped right away, the browser stops sending it
        dead = JSONResponse(
            {
                "error": {
                    "code": e.code,
                    "message": e.message,
                    "request_id": request.state.request_id,
                }
            },
            status.HTTP_401_UNAUTHORIZED,
        )
        _clear_refresh(dead)
        return dead
    return _session_out(response, issued)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT, summary="End this session")
async def logout(response: Response, session: SessionDep, token: RefreshCookie = None) -> None:
    await svc.logout(session, token)
    _clear_refresh(response)


@router.post("/logout-all", summary="End every session of this account")
async def logout_all(user: CurrentUser, response: Response, session: SessionDep) -> dict:
    count = await svc.logout_everywhere(session, user)
    _clear_refresh(response)
    return {"revoked": count}
