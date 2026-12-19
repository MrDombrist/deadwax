"""First start on a fresh database: migrate and seed, without anyone running commands.

Only on when auto_migrate is set (by itself on a Space or Vercel). Every process checks once,
and a Postgres advisory lock makes sure two cold starts do not migrate at the same time
"""

import asyncio
import logging
from pathlib import Path

from sqlalchemy import func, select, text
from sqlalchemy.ext.asyncio import create_async_engine
from sqlalchemy.pool import NullPool

from alembic import command
from alembic.config import Config
from alembic.script import ScriptDirectory
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models import Product

log = logging.getLogger("deadwax.bootstrap")

BACKEND = Path(__file__).resolve().parents[2]
LOCK_ID = 7_351_000  # any constant, the same for every instance
_ready = False
_lock = asyncio.Lock()


def _alembic() -> Config:
    cfg = Config(str(BACKEND / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND / "alembic"))
    cfg.attributes["keep_logging"] = True
    return cfg


async def _state(conn) -> tuple[str | None, int]:
    has_table = await conn.scalar(text("select to_regclass('alembic_version') is not null"))
    if not has_table:
        return None, 0
    version = await conn.scalar(text("select version_num from alembic_version"))
    products = await conn.scalar(select(func.count()).select_from(Product))
    return version, products or 0


async def ensure_ready() -> None:
    global _ready
    if _ready or not get_settings().auto_migrate:
        return
    async with _lock:
        if _ready:
            return
        settings = get_settings()
        cfg = _alembic()
        head = ScriptDirectory.from_config(cfg).get_current_head()
        url = settings.migration_database_url or str(settings.database_url)
        engine = create_async_engine(url, poolclass=NullPool)
        try:
            async with engine.connect() as conn:
                version, products = await _state(conn)
                if version == head and products:
                    _ready = True
                    return
                await conn.execute(text("select pg_advisory_lock(:id)"), {"id": LOCK_ID})
                try:
                    version, products = await _state(conn)
                    if version != head:
                        log.info("migrating %s -> %s", version, head)
                        await asyncio.to_thread(command.upgrade, cfg, "head")
                    if not products:
                        from app.seed import run

                        async with SessionLocal() as session:
                            log.info("seeded %s", await run(session))
                finally:
                    await conn.execute(text("select pg_advisory_unlock(:id)"), {"id": LOCK_ID})
                    await conn.commit()
        finally:
            await engine.dispose()
        _ready = True
