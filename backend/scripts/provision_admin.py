"""Safely create or promote an administrator without a predictable seeded credential."""

import argparse
import getpass

from sqlalchemy import select

from backend.app.core.config import get_settings
from backend.app.db.models import Role, User
from backend.app.db.session import create_database_engine, create_session_factory
from backend.app.schemas.auth import normalize_email
from backend.app.services.auth import hash_password


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--email", required=True)
    parser.add_argument("--display-name", default="Administrator")
    arguments = parser.parse_args()
    email = normalize_email(arguments.email)
    engine = create_database_engine(get_settings().database_url)
    with create_session_factory(engine)() as session:
        user = session.scalar(select(User).where(User.email == email))
        if user is None:
            password = getpass.getpass("New administrator password (12+ characters): ")
            confirmation = getpass.getpass("Confirm password: ")
            if password != confirmation or len(password) < 12:
                raise SystemExit("Passwords must match and contain at least 12 characters")
            user = User(
                email=email,
                display_name=arguments.display_name.strip()[:120],
                password_hash=hash_password(password),
                is_active=True,
            )
            session.add(user)
        elif not user.password_hash:
            password = getpass.getpass("Set administrator password (12+ characters): ")
            confirmation = getpass.getpass("Confirm password: ")
            if password != confirmation or len(password) < 12:
                raise SystemExit("Passwords must match and contain at least 12 characters")
            user.password_hash = hash_password(password)
            user.is_active = True
        admin = session.scalar(select(Role).where(Role.name == "admin"))
        if admin is None:
            admin = Role(name="admin", description="Application administrator")
            session.add(admin)
        if admin not in user.roles:
            user.roles.append(admin)
        session.commit()
        print(f"Administrator role provisioned for {email}.")
    engine.dispose()


if __name__ == "__main__":
    main()
