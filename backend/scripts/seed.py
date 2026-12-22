"""Create default roles and, if FIRST_ADMIN_* are set, the first administrator. Idempotent."""

import asyncio

from pydantic import EmailStr, TypeAdapter, ValidationError
from sqlalchemy import select

from app.core.config import get_settings
from app.core.permissions import DEFAULT_ROLE_PERMISSIONS, ROLE_DESCRIPTIONS
from app.core.security import hash_password
from app.db import registry  # noqa: F401
from app.db.session import dispose_engine, get_session_factory
from app.modules.users.models import Role, User


def check_admin_credentials(email: str, password: str) -> None:
    """Refuse values the login endpoint would reject, so the admin is never locked out."""
    try:
        TypeAdapter(EmailStr).validate_python(email)
    except ValidationError:
        raise SystemExit(
            "FIRST_ADMIN_EMAIL is not accepted by login (avoid .local, .test and localhost domains)"
        ) from None
    if len(password) < 10 or len(password.encode()) > 72:
        raise SystemExit("FIRST_ADMIN_PASSWORD needs at least 10 characters and at most 72 bytes")


async def main() -> None:
    settings = get_settings()
    async with get_session_factory()() as session:
        roles = {r.name: r for r in await session.scalars(select(Role))}
        for name, permissions in DEFAULT_ROLE_PERMISSIONS.items():
            if name not in roles:
                roles[name] = Role(name=name, description=ROLE_DESCRIPTIONS[name], permissions=permissions)
                session.add(roles[name])
        email, password = settings.first_admin_email, settings.first_admin_password
        if email and password:
            check_admin_credentials(email, password.get_secret_value())
            if not await session.scalar(select(User).where(User.email == email.lower())):
                session.add(User(
                    email=email.lower(), full_name="Administrator", is_superuser=True,
                    hashed_password=hash_password(password.get_secret_value()), roles=[roles["admin"]],
                ))
                print(f"Created administrator {email}")
        if bool(email) != bool(password):
            print("No administrator created: set BOTH FIRST_ADMIN_EMAIL and FIRST_ADMIN_PASSWORD.")
        await session.commit()
    await dispose_engine()
    print("Roles are in place.")


if __name__ == "__main__":
    asyncio.run(main())
