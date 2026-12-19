from collections.abc import AsyncIterator
from uuid import uuid4

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.pool import NullPool

from app.core.config import get_settings

settings = get_settings()

_engine_kw: dict = {"echo": settings.db_echo, "pool_pre_ping": True}
if settings.db_serverless:
    # vercel functions live for one request, so no pool on our side.
    # neon pooler (pgbouncer, transaction mode) does pooling and does not
    # support prepared statements cache
    _engine_kw = {
        "echo": settings.db_echo,
        "poolclass": NullPool,
        "connect_args": {
            "statement_cache_size": 0,
            # unique names, two requests on one pooled connection must not clash
            "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4()}__",
        },
    }

if "-pooler." in str(settings.database_url) and not settings.db_serverless:
    # a long running server behind the neon pooler: keep our pool, but the pooler runs in
    # transaction mode, so no statement cache and unique prepared statement names
    _engine_kw["connect_args"] = {
        "statement_cache_size": 0,
        "prepared_statement_name_func": lambda: f"__asyncpg_{uuid4()}__",
    }

engine = create_async_engine(str(settings.database_url), **_engine_kw)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, autoflush=False)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
