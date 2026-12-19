"""python -m app.seed"""

import asyncio

from app.db.session import SessionLocal, engine
from app.seed import run


async def main() -> None:
    async with SessionLocal() as session:
        print(await run(session))
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
