from fastapi.testclient import TestClient
from sqlalchemy import select

from backend.app.db.models import AuthSession, Role, User
from backend.app.services.auth import verify_password

PASSWORD = "correct horse battery staple"


def _register(client, email="reader@example.com"):
    return client.post(
        "/api/v1/auth/register",
        json={"email": email, "display_name": "Test Reader", "password": PASSWORD},
    )


def _csrf_headers(client):
    token = client.cookies.get(client.app.state.settings.csrf_cookie_name)
    return {"X-CSRF-Token": token}


def test_registration_hashes_password_and_session_logout_is_revocable(client):
    response = _register(client)
    assert response.status_code == 201
    assert response.json()["user"]["roles"] == ["reader"]
    assert "HttpOnly" in response.headers["set-cookie"]
    with client.app.state.session_factory() as session:
        user = session.scalar(select(User).where(User.email == "reader@example.com"))
        assert user.password_hash != PASSWORD
        assert verify_password(PASSWORD, user.password_hash)
        assert session.scalar(select(AuthSession).where(AuthSession.user_id == user.id)) is not None
    assert client.get("/api/v1/auth/me").status_code == 200
    bootstrap = client.get("/api/v1/auth/csrf", headers={"Origin": "http://localhost:5173"})
    assert bootstrap.status_code == 200
    assert bootstrap.json()["csrf_token"] == client.cookies.get(
        client.app.state.settings.csrf_cookie_name
    )
    assert (
        client.get("/api/v1/auth/csrf", headers={"Origin": "https://attacker.example"}).status_code
        == 403
    )
    assert client.post("/api/v1/auth/logout").status_code == 403
    assert client.post("/api/v1/auth/logout", headers=_csrf_headers(client)).status_code == 204
    assert client.get("/api/v1/auth/me").status_code == 401


def test_login_validation_duplicate_registration_and_account_update(client):
    assert _register(client).status_code == 201
    assert _register(client).status_code == 409
    client.cookies.clear()
    assert (
        client.post(
            "/api/v1/auth/login",
            json={"email": "reader@example.com", "password": "wrong"},
        ).status_code
        == 401
    )
    login = client.post(
        "/api/v1/auth/login",
        json={"email": "READER@example.com", "password": PASSWORD},
    )
    assert login.status_code == 200
    update = client.patch(
        "/api/v1/auth/me",
        headers=_csrf_headers(client),
        json={"display_name": "Updated Reader"},
    )
    assert update.status_code == 200
    assert update.json()["display_name"] == "Updated Reader"


def test_admin_role_is_server_enforced_and_csrf_protected(client):
    assert _register(client, "admin@example.com").status_code == 201
    assert client.get("/api/v1/admin/overview").status_code == 403
    with client.app.state.session_factory() as session:
        user = session.scalar(select(User).where(User.email == "admin@example.com"))
        role = Role(name="admin", description="Administrator")
        user.roles.append(role)
        session.commit()
    assert client.get("/api/v1/admin/overview").status_code == 200
    assert client.post("/api/v1/admin/news/ingest", json={"limit": 1}).status_code == 403


def test_auth_rate_limit_returns_retry_after(client):
    for _ in range(client.app.state.settings.auth_rate_limit):
        response = client.post(
            "/api/v1/auth/login",
            json={"email": "missing@example.com", "password": "wrong"},
        )
        assert response.status_code == 401
    blocked = client.post(
        "/api/v1/auth/login",
        json={"email": "missing@example.com", "password": "wrong"},
    )
    assert blocked.status_code == 429
    assert int(blocked.headers["retry-after"]) >= 1


def test_auth_rejects_untrusted_browser_origin(client):
    response = client.post(
        "/api/v1/auth/register",
        headers={"Origin": "https://attacker.example"},
        json={
            "email": "origin@example.com",
            "display_name": "Origin Test",
            "password": PASSWORD,
        },
    )
    assert response.status_code == 403


def test_password_change_keeps_current_session_and_revokes_others(client):
    assert _register(client).status_code == 201
    other_client = TestClient(client.app)
    assert (
        other_client.post(
            "/api/v1/auth/login",
            json={"email": "reader@example.com", "password": PASSWORD},
        ).status_code
        == 200
    )
    response = client.patch(
        "/api/v1/auth/me",
        headers=_csrf_headers(client),
        json={
            "current_password": PASSWORD,
            "new_password": "a different secure reader password",
        },
    )
    assert response.status_code == 200
    assert client.get("/api/v1/auth/me").status_code == 200
    assert other_client.get("/api/v1/auth/me").status_code == 401
    other_client.close()
    client.cookies.clear()
    assert (
        client.post(
            "/api/v1/auth/login",
            json={
                "email": "reader@example.com",
                "password": "a different secure reader password",
            },
        ).status_code
        == 200
    )
