import jwt
import pytest
from sqlalchemy import select

from app.models import AuditLog, RefreshToken
from tests.conftest import PASSWORD, signup

API = "/api/v1"


async def refresh_with(client, raw):
    client.cookies.clear()
    return await client.post(f"{API}/auth/refresh", headers={"Cookie": f"dw_refresh={raw}"})


async def test_register_signs_in_and_sets_http_only_cookie(client):
    r = await client.post(
        f"{API}/auth/register",
        json={"email": "New.Person@Example.com", "password": PASSWORD, "display_name": "New"},
    )
    assert r.status_code == 201
    body = r.json()
    assert body["user"]["email"] == "new.person@example.com"
    assert body["user"]["role"] == "customer"
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie and "samesite=strict" in cookie and "path=/api/v1/auth" in cookie

    me = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {body['access_token']}"})
    assert me.status_code == 200
    assert me.json()["display_name"] == "New"


@pytest.mark.parametrize(
    ("password", "why"),
    [
        ("short", "at least"),
        ("qwertyuiop123", "common"),
        ("aaaaaaaaaaaa", "common"),
        ("myname-is-long-enough", "email"),
    ],
)
async def test_weak_passwords_are_refused(client, password, why):
    r = await client.post(
        f"{API}/auth/register",
        json={"email": "myname@example.com", "password": password, "display_name": "Me"},
    )
    assert r.status_code == 422
    assert why in r.text


async def test_role_can_not_be_sent_on_register(client):
    r = await client.post(
        f"{API}/auth/register",
        json={
            "email": "sneaky@example.com",
            "password": PASSWORD,
            "display_name": "S",
            "role": "admin",
        },
    )
    assert r.status_code == 422


async def test_duplicate_email(client, user):
    r = await client.post(
        f"{API}/auth/register",
        json={"email": user["email"].upper(), "password": PASSWORD, "display_name": "Twin"},
    )
    assert r.status_code == 409


async def test_unknown_email_and_wrong_password_look_the_same(client, user):
    a = await client.post(
        f"{API}/auth/login", json={"email": "nobody@example.com", "password": PASSWORD}
    )
    b = await client.post(
        f"{API}/auth/login", json={"email": user["email"], "password": "not-the-password"}
    )
    assert a.status_code == b.status_code == 401
    assert a.json()["error"]["message"] == b.json()["error"]["message"]


async def test_lockout_after_five_failures(client, user, db):
    for _ in range(4):
        r = await client.post(
            f"{API}/auth/login", json={"email": user["email"], "password": "wrong-password"}
        )
        assert r.status_code == 401
    r = await client.post(
        f"{API}/auth/login", json={"email": user["email"], "password": "wrong-password"}
    )
    assert r.status_code == 429
    assert int(r.headers["retry-after"]) >= 15 * 60 - 5

    # even the right password waits now
    r = await client.post(f"{API}/auth/login", json={"email": user["email"], "password": PASSWORD})
    assert r.status_code == 429

    logged = await db.scalar(
        select(AuditLog).where(AuditLog.action == "auth.lockout", AuditLog.actor_id == user["id"])
    )
    assert (
        logged is not None and "@" in logged.payload["email"] and "***" in logged.payload["email"]
    )


async def test_refresh_rotates_and_reuse_kills_the_family(client, user, db):
    first = user["refresh"]
    r = await refresh_with(client, first)
    assert r.status_code == 200
    second = client.cookies.get("dw_refresh")
    assert second and second != first

    # the stolen old token comes back
    r = await refresh_with(client, first)
    assert r.status_code == 401
    assert (
        'dw_refresh=""' in r.headers.get("set-cookie", "")
        or "max-age=0" in r.headers.get("set-cookie", "").lower()
    )

    # and the fresh one died with it
    r = await refresh_with(client, second)
    assert r.status_code == 401
    assert await db.scalar(
        select(AuditLog.id).where(
            AuditLog.action == "auth.refresh_reuse", AuditLog.actor_id == user["id"]
        )
    )


async def test_only_the_hash_of_refresh_token_is_stored(user, db):
    rows = (
        await db.scalars(select(RefreshToken.token_hash).where(RefreshToken.user_id == user["id"]))
    ).all()
    assert rows and user["refresh"] not in rows and all(len(h) == 64 for h in rows)


async def test_logout_ends_the_session(client, user):
    client.cookies.clear()
    r = await client.post(f"{API}/auth/logout", headers={"Cookie": f"dw_refresh={user['refresh']}"})
    assert r.status_code == 204
    assert (await refresh_with(client, user["refresh"])).status_code == 401


@pytest.mark.parametrize("kind", ["none_alg", "wrong_key", "refresh_type", "garbage"])
async def test_forged_tokens(client, user, kind):
    claims = {
        "sub": str(user["id"]),
        "type": "access",
        "iss": "deadwax",
        "aud": "deadwax-web",
        "iat": 1,
        "exp": 4102444800,
    }
    token = {
        "none_alg": jwt.encode(claims, key=None, algorithm="none"),
        "wrong_key": jwt.encode(claims, "x" * 40, algorithm="HS256"),
        "refresh_type": None,
        "garbage": "not.a.jwt",
    }[kind]
    if token is None:
        from app.core.config import get_settings

        token = jwt.encode(
            {**claims, "type": "refresh"},
            get_settings().jwt_secret.get_secret_value(),
            algorithm="HS256",
        )
    r = await client.get(f"{API}/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 401


async def test_password_change_signs_out_everywhere(client, user):
    r = await client.post(
        f"{API}/me/password",
        headers=user["headers"],
        json={"current_password": PASSWORD, "new_password": "brand-new-groove-77"},
    )
    assert r.status_code == 204
    assert (await refresh_with(client, user["refresh"])).status_code == 401
    r = await client.post(
        f"{API}/auth/login", json={"email": user["email"], "password": "brand-new-groove-77"}
    )
    assert r.status_code == 200


async def test_deleted_account_is_anonymized_and_can_not_sign_in(client):
    u = await signup(client, "Leaver")
    r = await client.request(
        "DELETE", f"{API}/me", headers=u["headers"], json={"password": PASSWORD}
    )
    assert r.status_code == 204
    assert (await client.get(f"{API}/me", headers=u["headers"])).status_code == 401
    r = await client.post(f"{API}/auth/login", json={"email": u["email"], "password": PASSWORD})
    assert r.status_code == 401
