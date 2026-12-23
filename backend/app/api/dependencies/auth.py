"""Cookie-session authentication and CSRF dependencies."""

import hmac
from datetime import UTC, datetime, timedelta
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from backend.app.db.models import AuthSession, User
from backend.app.db.session import get_db
from backend.app.services.auth import find_session, session_is_active

DBSession = Annotated[Session, Depends(get_db)]


def verify_origin(request: Request) -> None:
    origin = request.headers.get("origin")
    if origin and origin not in request.app.state.settings.allowed_origins:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Request origin is not allowed")


def optional_auth_session(request: Request, session: DBSession) -> AuthSession | None:
    settings = request.app.state.settings
    record = find_session(session, request.cookies.get(settings.session_cookie_name))
    if record is None or not session_is_active(record):
        return None
    now = datetime.now(UTC)
    last_seen = record.last_seen_at
    if last_seen.tzinfo is None:
        last_seen = last_seen.replace(tzinfo=UTC)
    if now - last_seen > timedelta(minutes=5):
        record.last_seen_at = now
        session.commit()
    request.state.auth_session = record
    request.state.current_user = record.user
    return record


def require_auth_session(
    record: Annotated[AuthSession | None, Depends(optional_auth_session)],
) -> AuthSession:
    if record is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    return record


def require_user(
    record: Annotated[AuthSession, Depends(require_auth_session)],
) -> User:
    return record.user


def verify_csrf(
    request: Request,
    record: Annotated[AuthSession, Depends(require_auth_session)],
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> AuthSession:
    verify_origin(request)
    cookie_token = request.cookies.get(request.app.state.settings.csrf_cookie_name)
    if (
        not x_csrf_token
        or not hmac.compare_digest(x_csrf_token, record.csrf_token)
        or (cookie_token is not None and not hmac.compare_digest(x_csrf_token, cookie_token))
    ):
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="CSRF validation failed")
    return record
