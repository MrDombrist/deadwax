"""python -m app.cli create-admin you@example.com

The password is typed at a hidden prompt or read from DW_ADMIN_PASSWORD,
it never goes into shell history or the repository"""

import argparse
import asyncio
import getpass
import os
import sys

from sqlalchemy import select

from app.db.session import SessionLocal, engine
from app.models import Role, User
from app.security.passwords import hash_password, password_problem


async def create_admin(email: str, name: str) -> None:
    password = os.environ.get("DW_ADMIN_PASSWORD") or getpass.getpass("Admin password: ")
    if problem := password_problem(password, email):
        sys.exit(problem)
    async with SessionLocal() as session:
        user = await session.scalar(select(User).where(User.email == email))
        if user is None:
            user = User(email=email, display_name=name, password_hash="")
            session.add(user)
        user.password_hash = hash_password(password)
        user.role = Role.admin
        user.is_active = True
        user.locked_until = None
        await session.commit()
    await engine.dispose()
    print(f"{email} is an admin now")


def main() -> None:
    parser = argparse.ArgumentParser(prog="python -m app.cli")
    sub = parser.add_subparsers(dest="cmd", required=True)
    admin = sub.add_parser("create-admin", help="create an admin or promote an existing account")
    admin.add_argument("email")
    admin.add_argument("--name", default="Admin")
    args = parser.parse_args()
    if args.cmd == "create-admin":
        asyncio.run(create_admin(args.email.lower(), args.name))


if __name__ == "__main__":
    main()
