import re
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.routing import iter_route_contexts
from helpers import MISSING_ID, login_header, new_user, save

from app.config import settings
from app.main import app

# The only routes that work without a login. Every new route needs one, unless
# the spec says something else.
PUBLIC_ROUTES = {
    ("GET", "/api/docs"),
    ("GET", "/api/openapi.json"),
    ("GET", "/api/health"),
    ("POST", "/api/auth/register"),
    ("POST", "/api/auth/login"),
}


def get_all_routes() -> set[tuple[str, str]]:
    """Return the method and path of every route, also of those not in the docs."""
    return {
        (method, route.path)
        for route in iter_route_contexts(app.routes)
        # A mounted app has no methods.
        for method in route.methods or {"GET"}
        if method != "HEAD"
    }


def new_token(secret=settings.jwt_secret, algorithm="HS256", **claims) -> str:
    """Create a token that differs in one way from those of the app."""
    values = {"exp": datetime.now(UTC) + timedelta(days=1)} | claims
    return jwt.encode(values, secret, algorithm=algorithm)


def get_me(client, token: str):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


def assert_not_authenticated(response) -> None:
    assert response.status_code == 401
    assert response.json() == {"detail": "Not authenticated"}
    assert response.headers["www-authenticate"] == "Bearer"


def test_every_route_needs_a_login_except_the_public_ones(client):
    routes = get_all_routes()
    assert routes >= PUBLIC_ROUTES
    assert ("GET", "/api/auth/me") in routes

    for method, path in sorted(routes - PUBLIC_ROUTES):
        # A route like /vehicles/{vehicle_id} is called as /vehicles/1.
        response = client.request(method, re.sub(r"{[^}]+}", "1", path))
        assert response.status_code == 401, f"{method} {path} works without a login"


def test_me_returns_the_user_the_token_belongs_to(client, session, user):
    other = save(session, new_user())

    for each in (user, other):
        response = client.get("/api/auth/me", headers=login_header(each))
        assert response.status_code == 200
        assert response.json() == {"email": each.email}


def test_a_changed_token_does_not_work(client, session, user):
    other = save(session, new_user())
    header, _, signature = new_token(sub=str(user.id)).split(".")
    claims = new_token(sub=str(other.id)).split(".")[1]

    assert_not_authenticated(get_me(client, f"{header}.{claims}.{signature}"))


@pytest.mark.parametrize(
    "header", [None, "", "Bearer", "Bearer ", "Bearer no-token", "Bearer a.b.c"]
)
def test_a_missing_or_unreadable_token_gives_401(client, header):
    headers = {} if header is None else {"Authorization": header}

    assert_not_authenticated(client.get("/api/auth/me", headers=headers))


def test_a_token_needs_the_word_bearer(client, user):
    token = new_token(sub=str(user.id))

    for header in (token, f"Basic {token}"):
        response = client.get("/api/auth/me", headers={"Authorization": header})
        assert_not_authenticated(response)


@pytest.mark.parametrize(
    "changes",
    [
        {"secret": "another secret with enough characters"},
        {"secret": None, "algorithm": "none"},
        {"exp": datetime(2026, 1, 1, tzinfo=UTC)},
    ],
    ids=["another secret", "unsigned", "expired"],
)
def test_an_invalid_token_gives_401(client, user, changes):
    assert get_me(client, new_token(sub=str(user.id))).status_code == 200

    assert_not_authenticated(get_me(client, new_token(sub=str(user.id), **changes)))


def test_a_token_without_an_expiry_time_gives_401(client, user):
    token = jwt.encode({"sub": str(user.id)}, settings.jwt_secret, algorithm="HS256")

    assert_not_authenticated(get_me(client, token))


def test_a_token_of_a_deleted_user_gives_401(client, session, user):
    headers = login_header(user)
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    session.delete(user)
    session.flush()

    assert_not_authenticated(client.get("/api/auth/me", headers=headers))


def test_a_token_of_a_user_who_never_existed_gives_401(client):
    assert_not_authenticated(get_me(client, new_token(sub=str(MISSING_ID))))
