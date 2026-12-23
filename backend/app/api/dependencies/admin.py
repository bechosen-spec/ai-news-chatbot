"""Administrator role protection with a scoped legacy automation credential."""

import hmac
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request, status

from backend.app.api.dependencies.auth import optional_auth_session, verify_csrf
from backend.app.db.models import AuthSession


def require_admin(
    request: Request,
    record: Annotated[AuthSession | None, Depends(optional_auth_session)],
    x_admin_key: str | None = Header(default=None),
) -> str:
    configured = request.app.state.settings.admin_api_key
    if configured is not None and x_admin_key is not None:
        if hmac.compare_digest(x_admin_key, configured.get_secret_value()):
            request.state.admin_actor = "automation:admin_api_key"
            return request.state.admin_actor
    if record is None:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED, detail="Administrator authentication required"
        )
    if "admin" not in {role.name for role in record.user.roles}:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Administrator role required")
    if request.method not in {"GET", "HEAD", "OPTIONS"}:
        verify_csrf(request, record, request.headers.get("x-csrf-token"))
    request.state.admin_actor = f"user:{record.user.id}"
    return request.state.admin_actor


require_admin_key = require_admin
