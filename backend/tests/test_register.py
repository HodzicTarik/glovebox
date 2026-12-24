from datetime import UTC, datetime, timedelta

import jwt
import pytest
from helpers import ids
from sqlalchemy import select

from app.auth import check_password
from app.config import settings
from app.models import User

EMAIL = "new@example.com"
PASSWORD = "correct horse"


def register(client, **changes):
    values = {"email": EMAIL, "password": PASSWORD}
    return client.post("/api/auth/register", json=values | changes)


def get_user(session) -> User:
    return session.scalars(select(User)).one()


def test_a_new_user_gets_a_token_that_is_valid_for_7_days(client, session):
    before = datetime.now(UTC).replace(microsecond=0)
    response = register(client)
    after = datetime.now(UTC)

    assert response.status_code == 201
    assert response.json().keys() == {"access_token"}
    claims = jwt.decode(
        response.json()["access_token"], settings.jwt_secret, algorithms=["HS256"]
    )
    assert claims.keys() == {"sub", "exp"}
    assert claims["sub"] == str(get_user(session).id)
    expires = datetime.fromtimestamp(claims["exp"], UTC)
    assert before <= expires - timedelta(days=7) <= after


def test_the_password_is_saved_as_an_argon2_hash(client, session):
    register(client)

    password_hash = get_user(session).password_hash
    assert password_hash.startswith("$argon2")
    assert PASSWORD not in password_hash
    assert check_password(PASSWORD, password_hash)
    assert not check_password("wrong horse", password_hash)


def test_the_email_is_saved_in_lowercase_and_without_spaces(client, session):
    assert register(client, email=" New@Example.COM ").status_code == 201

    assert get_user(session).email == EMAIL


@pytest.mark.parametrize("email", [EMAIL, "NEW@example.com"])
def test_an_email_can_be_registered_only_once(client, session, email):
    register(client)
    first = get_user(session)
    saved = (first.id, first.email, first.password_hash)

    response = register(client, email=email, password="another password")

    assert response.status_code == 409
    assert response.json() == {"detail": "This email is already registered"}
    session.expire_all()
    user = get_user(session)
    assert (user.id, user.email, user.password_hash) == saved


@pytest.mark.parametrize("length", [8, 128])
def test_a_password_can_have_8_to_128_characters(client, length):
    assert register(client, password="x" * length).status_code == 201


@pytest.mark.parametrize("length", [0, 7, 129])
def test_other_password_lengths_are_invalid(client, session, length):
    response = register(client, password="x" * length)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "password"]
    assert ids(session, User) == set()


@pytest.mark.parametrize("email", ["", "new", "new@", "new@example", "a b@example.com"])
def test_an_invalid_email_is_refused(client, session, email):
    response = register(client, email=email)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", "email"]
    assert ids(session, User) == set()


@pytest.mark.parametrize("field", ["email", "password"])
def test_both_fields_are_required(client, session, field):
    values = {"email": EMAIL, "password": PASSWORD}
    del values[field]

    response = client.post("/api/auth/register", json=values)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert ids(session, User) == set()


@pytest.mark.parametrize(
    "values",
    [
        {"email": EMAIL, "password": "secret7"},
        {"email": EMAIL, "password": "secret7" * 20},
        {"email": "new", "password": "secret7 and more"},
        {"password": "secret7 and more"},
        {"email": EMAIL, "password": ["secret7"]},
        ["secret7"],
    ],
)
def test_a_422_response_does_not_repeat_the_password(client, values):
    response = client.post("/api/auth/register", json=values)

    assert response.status_code == 422
    assert "secret7" not in response.text
