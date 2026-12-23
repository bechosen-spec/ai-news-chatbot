"""Application-session identity for owner-scoped chat."""

from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends, Request

from backend.app.api.dependencies.auth import require_auth_session, verify_csrf
from backend.app.db.models import AuthSession
from backend.app.services.auth import user_subject


@dataclass(frozen=True)
class ChatPrincipal:
    subject: str
    user_id: str


def require_chat_principal(
    request: Request,
    record: Annotated[AuthSession, Depends(require_auth_session)],
) -> ChatPrincipal:
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        verify_csrf(request, record, request.headers.get("x-csrf-token"))
    return ChatPrincipal(subject=user_subject(record.user), user_id=record.user.id)
