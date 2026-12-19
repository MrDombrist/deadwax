"""Tests run against a real Postgres: FTS, trigram, row locks and enums are part of
what we test, a sqlite stand in would hide exactly the interesting bugs

A fresh deadwax_test database is created for every run and migrated with alembic,
so the migration itself is tested too
"""

import os
import subprocess
import sys
import uuid
from pathlib import Path

ADMIN_URL = os.environ.get(
    "DW_TEST_ADMIN_URL", "postgresql://deadwax:deadwax@127.0.0.1:5433/deadwax"
)
TEST_DB = "deadwax_test"
os.environ.update(
    DW_ENV="test",
    DW_DATABASE_URL=ADMIN_URL.rsplit("/", 1)[0] + f"/{TEST_DB}",
    DW_COOKIE_SECURE="false",
)

import asyncpg  # noqa: E402
import httpx  # noqa: E402
import pytest  # noqa: E402

BACKEND = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="session", autouse=True)
async def database():
    conn = await asyncpg.connect(ADMIN_URL)
    await conn.execute(f'DROP DATABASE IF EXISTS "{TEST_DB}" WITH (FORCE)')
    await conn.execute(f'CREATE DATABASE "{TEST_DB}"')
    await conn.close()
    # fixed command, no user input; blocking is fine once per test run
    subprocess.run(  # noqa: S603, ASYNC221
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND,
        check=True,
        env=os.environ.copy(),
    )
    from app.db.session import SessionLocal, engine
    from app.seed import run

    async with SessionLocal() as session:
        await run(session)
    yield
    await engine.dispose()


@pytest.fixture(autouse=True)
def fresh_rate_limits():
    from app.security.ratelimit import limiter

    limiter.reset()


@pytest.fixture
async def client():
    from app.main import app

    transport = httpx.ASGITransport(app=app, client=("127.0.0.1", 50000))
    async with httpx.AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


@pytest.fixture
async def db():
    from app.db.session import SessionLocal

    async with SessionLocal() as session:
        yield session


PASSWORD = "crate-digging-2024"


async def signup(client: httpx.AsyncClient, name: str = "Tester") -> dict:
    email = f"{name.lower()}-{uuid.uuid4().hex[:10]}@example.com"
    r = await client.post(
        "/api/v1/auth/register", json={"email": email, "password": PASSWORD, "display_name": name}
    )
    assert r.status_code == 201, r.text
    body = r.json()
    return {
        "email": email,
        "id": uuid.UUID(body["user"]["id"]),
        "headers": {"Authorization": f"Bearer {body['access_token']}"},
        "refresh": client.cookies.get("dw_refresh"),
    }


@pytest.fixture
async def user(client):
    return await signup(client, "Buyer")


@pytest.fixture
async def admin(client, db):
    from sqlalchemy import update

    from app.models import Role, User

    a = await signup(client, "Boss")
    await db.execute(update(User).where(User.id == a["id"]).values(role=Role.admin))
    await db.commit()
    return a
