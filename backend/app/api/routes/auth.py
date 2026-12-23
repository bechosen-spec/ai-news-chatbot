"""Registration, login, logout, and account management."""

from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from backend.app.api.dependencies.auth import (
    require_auth_session,
    require_user,
    verify_csrf,
    verify_origin,
)
from backend.app.db.models import AuthSession, Role, User
from backend.app.db.session import get_db
from backend.app.schemas.auth import (
    AccountUpdateRequest,
    AuthResponse,
    CsrfResponse,
    LoginRequest,
    RegisterRequest,
    UserResponse,
)
from backend.app.services.auth import (
    clear_session_cookies,
    hash_password,
    issue_session,
    set_session_cookies,
    verify_password,
)

router = APIRouter(prefix="/api/v1/auth", tags=["authentication"])
DBSession = Annotated[Session, Depends(get_db)]


def _user_response(user: User) -> UserResponse:
    return UserResponse(
        id=user.id,
        email=user.email,
        display_name=user.display_name,
        roles=sorted(role.name for role in user.roles),
        is_active=user.is_active,
    )


def _reader_role(session: Session) -> Role:
    role = session.scalar(select(Role).where(Role.name == "reader"))
    if role is None:
        role = Role(name="reader", description="Authenticated news reader")
        session.add(role)
        session.flush()
    return role


@router.post("/register", response_model=AuthResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: RegisterRequest,
    request: Request,
    response: Response,
    session: DBSession,
) -> AuthResponse:
    verify_origin(request)
    request.app.state.auth_limiter.check(request, "register")
    if session.scalar(select(User.id).where(User.email == payload.email)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="An account already exists")
    user = User(
        email=payload.email,
        display_name=payload.display_name,
        password_hash=hash_password(payload.password),
        is_active=True,
        roles=[_reader_role(session)],
    )
    session.add(user)
    try:
        session.flush()
    except IntegrityError as error:
        session.rollback()
        raise HTTPException(status.HTTP_409_CONFLICT, detail="An account already exists") from error
    issued = issue_session(session, user, request, request.app.state.settings)
    session.commit()
    set_session_cookies(response, issued, request.app.state.settings)
    return AuthResponse(user=_user_response(user), csrf_token=issued.csrf_token)


@router.post("/login", response_model=AuthResponse)
def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    session: DBSession,
) -> AuthResponse:
    verify_origin(request)
    request.app.state.auth_limiter.check(request, "login")
    user = session.scalar(select(User).where(User.email == payload.email))
    if (
        user is None
        or not user.is_active
        or not verify_password(payload.password, user.password_hash)
    ):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Invalid email or password")
    issued = issue_session(session, user, request, request.app.state.settings)
    user.last_login_at = datetime.now(UTC)
    session.commit()
    set_session_cookies(response, issued, request.app.state.settings)
    return AuthResponse(user=_user_response(user), csrf_token=issued.csrf_token)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
def logout(
    request: Request,
    response: Response,
    session: DBSession,
    record: Annotated[AuthSession, Depends(verify_csrf)],
) -> None:
    record.revoked_at = datetime.now(UTC)
    session.commit()
    clear_session_cookies(response, request.app.state.settings)


@router.get("/me", response_model=UserResponse)
def current_user(user: Annotated[User, Depends(require_user)]) -> UserResponse:
    return _user_response(user)


@router.get("/csrf", response_model=CsrfResponse)
def csrf_bootstrap(
    request: Request,
    record: Annotated[AuthSession, Depends(require_auth_session)],
) -> CsrfResponse:
    verify_origin(request)
    return CsrfResponse(csrf_token=record.csrf_token)


@router.patch("/me", response_model=UserResponse)
def update_account(
    payload: AccountUpdateRequest,
    session: DBSession,
    record: Annotated[AuthSession, Depends(verify_csrf)],
) -> UserResponse:
    user = record.user
    if payload.display_name is not None:
        user.display_name = payload.display_name
    if payload.new_password is not None:
        if not verify_password(payload.current_password or "", user.password_hash):
            raise HTTPException(status.HTTP_400_BAD_REQUEST, detail="Current password is incorrect")
        user.password_hash = hash_password(payload.new_password)
        session.execute(
            update(AuthSession)
            .where(AuthSession.user_id == user.id, AuthSession.id != record.id)
            .values(revoked_at=datetime.now(UTC))
        )
    user.updated_at = datetime.now(UTC)
    session.commit()
    return _user_response(user)
