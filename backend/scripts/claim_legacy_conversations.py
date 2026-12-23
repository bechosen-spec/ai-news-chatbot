"""Explicitly associate a verified Phase 2B subject with an application account."""

import argparse

from sqlalchemy import select, update

from backend.app.core.config import get_settings
from backend.app.db.models import ChatConversation, User
from backend.app.db.session import create_database_engine, create_session_factory
from backend.app.schemas.auth import normalize_email
from backend.app.services.auth import user_subject


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--legacy-subject", required=True)
    parser.add_argument("--email", required=True)
    parser.add_argument("--confirm", action="store_true")
    arguments = parser.parse_args()
    if not arguments.confirm:
        raise SystemExit("Re-run with --confirm after verifying the legacy subject owner")
    engine = create_database_engine(get_settings().database_url)
    with create_session_factory(engine)() as session:
        user = session.scalar(select(User).where(User.email == normalize_email(arguments.email)))
        if user is None:
            raise SystemExit("Target account does not exist")
        result = session.execute(
            update(ChatConversation)
            .where(
                ChatConversation.owner_subject == arguments.legacy_subject,
                ChatConversation.user_id.is_(None),
            )
            .values(owner_subject=user_subject(user), user_id=user.id)
        )
        session.commit()
        print(f"Claimed {result.rowcount} conversation(s) for {user.email}.")
    engine.dispose()


if __name__ == "__main__":
    main()
