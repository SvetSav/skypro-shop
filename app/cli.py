"""
CLI приложения.

Использование:
    python -m app.cli create-admin \\
        --email admin@example.com \\
        --password 'StrongPass1!' \\
        --phone '+71234567890'

Почему первый админ создаётся через CLI, а не через публичный API:
- Публичный эндпоинт смены роли = вектор эскалации привилегий:
  злоумышленник может зарегистрироваться и повысить себя до админа.
- CLI требует доступа к серверу/контейнеру (доверенный внеполосный канал).
- Стандартная практика bootstrap для администратора.
"""

import argparse
import asyncio
import sys

from app.db.session import async_session_maker
from app.services.auth_service import (
    EmailAlreadyExists,
    PhoneAlreadyExists,
    create_admin_user,
)


async def _create_admin(
    email: str, password: str, phone: str, full_name: str
) -> int:
    async with async_session_maker() as db:
        try:
            user = await create_admin_user(db, email, password, phone, full_name)
        except EmailAlreadyExists:
            print(f"Error: user with email {email!r} already exists", file=sys.stderr)
            return 1
        except PhoneAlreadyExists:
            print(f"Error: phone {phone!r} already in use", file=sys.stderr)
            return 1

    print(
        f"Admin created: id={user.id}, email={user.email}, "
        f"phone={user.phone}, is_admin={user.is_admin}"
    )
    return 0


def main() -> None:
    parser = argparse.ArgumentParser(
        prog="python -m app.cli",
        description="Skypro Shop administrative CLI",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    create = sub.add_parser(
        "create-admin",
        help="Create an admin user (bootstrap, trusted channel only).",
    )
    create.add_argument("--email", required=True)
    create.add_argument("--password", required=True)
    create.add_argument("--phone", required=True)
    create.add_argument("--full-name", default="Administrator")

    args = parser.parse_args()

    if args.command == "create-admin":
        exit_code = asyncio.run(
            _create_admin(
                args.email, args.password, args.phone, args.full_name
            )
        )
        sys.exit(exit_code)


if __name__ == "__main__":
    main()
