"""Registration, login with lockout, refresh rotation with reuse detection

Login failures are counted on the user row, under SELECT ... FOR UPDATE, so ten parallel
guesses can not slip past the counter and the lockout survives restarts
"""

import secrets
import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.errors import Conflict, Forbidden, TooManyRequests, Unauthorized, Unprocessable
from app.models import RefreshToken, User
from app.schemas.auth import RegisterIn
from app.security.passwords import (
    burn_verify_time,
    hash_password,
    password_problem,
    verify_password,
)
from app.security.tokens import create_access_token, hash_token, new_refresh_token, utcnow
from app.services.audit import audit, mask_email

WRONG_CREDENTIALS = "Wrong email or password"
SESSION_GONE = "Session expired, please sign in again"
MAX_LOCK_MINUTES = 24 * 60


@dataclass
class Issued:
    user: User
    access_token: str
    expires_in: int
    refresh_token: str


async def register(session: AsyncSession, data: RegisterIn, ip: str | None) -> User:
    user = User(
        email=data.email,
        password_hash=hash_password(data.password),
        display_name=data.display_name,
    )
    session.add(user)
    try:
        await session.flush()
    except IntegrityError as e:
        await session.rollback()
        raise Conflict("This email is already registered") from e
    audit(session, "auth.register", actor_id=user.id, entity="user", entity_id=user.id, ip=ip)
    await session.commit()
    return user


def _issue(
    session: AsyncSession, user: User, family: uuid.UUID, ip: str | None, ua: str | None
) -> Issued:
    s = get_settings()
    raw, digest = new_refresh_token()
    now = utcnow()
    session.add(
        RefreshToken(
            user_id=user.id,
            token_hash=digest,
            family_id=family,
            created_at=now,
            expires_at=now + timedelta(days=s.refresh_token_ttl_days),
            user_agent=(ua or "")[:255] or None,
            ip=ip,
        )
    )
    access, ttl = create_access_token(user.id, user.role.value)
    return Issued(user, access, ttl, raw)


def _lock_seconds(user: User) -> int:
    if user.locked_until is None:
        return 0
    return max(1, int((user.locked_until - utcnow()).total_seconds()))


async def login(
    session: AsyncSession, email: str, password: str, ip: str | None, ua: str | None
) -> Issued:
    s = get_settings()
    user = (
        await session.execute(select(User).where(User.email == email).with_for_update())
    ).scalar_one_or_none()

    if user is None:
        burn_verify_time(password)  # same timing as a real check, so emails do not leak
        raise Unauthorized(WRONG_CREDENTIALS)

    if user.locked_until and user.locked_until > utcnow():
        raise TooManyRequests(
            "Too many failed attempts, the account is locked for a while", _lock_seconds(user)
        )

    ok, new_hash = verify_password(password, user.password_hash)
    if not ok:
        user.failed_logins += 1
        if user.failed_logins >= s.login_max_failures:
            # every next lockout is twice as long: 15, 30, 60 minutes ... up to a day
            user.lockouts += 1
            minutes = min(s.login_lockout_min * 2 ** (user.lockouts - 1), MAX_LOCK_MINUTES)
            user.locked_until = utcnow() + timedelta(minutes=minutes)
            user.failed_logins = 0
            audit(
                session,
                "auth.lockout",
                actor_id=user.id,
                entity="user",
                entity_id=user.id,
                payload={"minutes": minutes, "email": mask_email(user.email)},
                ip=ip,
            )
            await session.commit()
            raise TooManyRequests(
                "Too many failed attempts, the account is locked for a while", minutes * 60
            )
        await session.commit()
        raise Unauthorized(WRONG_CREDENTIALS)

    if not user.is_active:
        await session.rollback()
        raise Forbidden("This account is disabled")

    user.failed_logins = 0
    user.locked_until = None
    if new_hash:
        user.password_hash = new_hash
    issued = _issue(session, user, uuid.uuid4(), ip, ua)
    audit(session, "auth.login", actor_id=user.id, entity="user", entity_id=user.id, ip=ip)
    await session.commit()
    return issued


async def _revoke_family(session: AsyncSession, family_id: uuid.UUID) -> None:
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.family_id == family_id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )


async def refresh(session: AsyncSession, raw: str | None, ip: str | None, ua: str | None) -> Issued:
    if not raw or len(raw) > 128:
        raise Unauthorized(SESSION_GONE)
    token = (
        await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw)).with_for_update()
        )
    ).scalar_one_or_none()
    if token is None:
        raise Unauthorized(SESSION_GONE)

    if token.used_at is not None or token.revoked_at is not None:
        # an old token came back: somebody copied it. Kill every session of that login
        await _revoke_family(session, token.family_id)
        audit(
            session,
            "auth.refresh_reuse",
            actor_id=token.user_id,
            entity="refresh_family",
            entity_id=token.family_id,
            ip=ip,
        )
        await session.commit()
        raise Unauthorized(SESSION_GONE)

    user = await session.get(User, token.user_id)
    if token.expires_at <= utcnow() or user is None or not user.is_active:
        await session.rollback()
        raise Unauthorized(SESSION_GONE)

    token.used_at = utcnow()
    issued = _issue(session, user, token.family_id, ip, ua)
    await session.commit()
    return issued


async def logout(session: AsyncSession, raw: str | None) -> None:
    if not raw or len(raw) > 128:
        return
    token = (
        await session.execute(
            select(RefreshToken).where(RefreshToken.token_hash == hash_token(raw))
        )
    ).scalar_one_or_none()
    if token:
        await _revoke_family(session, token.family_id)
        await session.commit()


async def logout_everywhere(session: AsyncSession, user: User) -> int:
    result = await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    await session.commit()
    return result.rowcount or 0


async def change_password(
    session: AsyncSession, user: User, current: str, new: str, ip: str | None
) -> None:
    ok, _ = verify_password(current, user.password_hash)
    if not ok:
        raise Unauthorized("Current password is wrong")
    if problem := password_problem(new, user.email):
        raise Unprocessable(problem)
    user.password_hash = hash_password(new)
    # a changed password ends every other session too
    await session.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow())
    )
    audit(
        session, "auth.password_changed", actor_id=user.id, entity="user", entity_id=user.id, ip=ip
    )
    await session.commit()


async def delete_account(session: AsyncSession, user: User, password: str, ip: str | None) -> None:
    """Orders must stay for accounting, so the person is anonymized instead of deleted"""
    ok, _ = verify_password(password, user.password_hash)
    if not ok:
        raise Unauthorized("Password is wrong")
    user.email = f"deleted-{user.id.hex}@deadwax.invalid"
    user.display_name = "Deleted user"
    user.password_hash = hash_password(secrets.token_urlsafe(32))
    user.is_active = False
    await session.execute(
        update(RefreshToken).where(RefreshToken.user_id == user.id).values(revoked_at=utcnow())
    )
    audit(
        session, "auth.account_deleted", actor_id=user.id, entity="user", entity_id=user.id, ip=ip
    )
    await session.commit()
