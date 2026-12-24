import pytest
from helpers import new_user, save

from app.auth import hash_password

EMAIL = "owner@example.com"
PASSWORD = "correct horse"
WRONG = {"detail": "Wrong email or password"}


@pytest.fixture
def owner(session):
    """A user who can log in."""
    return save(session, new_user(email=EMAIL, password_hash=hash_password(PASSWORD)))


def login(client, **changes):
    values = {"email": EMAIL, "password": PASSWORD}
    return client.post("/api/auth/login", json=values | changes)


def get_me(client, token: str):
    return client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})


@pytest.mark.parametrize("email", [EMAIL, "Owner@Example.COM", f" {EMAIL} "])
def test_the_right_email_and_password_give_a_token(client, owner, email):
    response = login(client, email=email)

    assert response.status_code == 200
    assert response.json().keys() == {"access_token"}
    assert get_me(client, response.json()["access_token"]).json() == {"email": EMAIL}


def test_a_new_user_is_logged_in_and_can_log_in_again(client):
    values = {"email": "new@example.com", "password": PASSWORD}

    registered = client.post("/api/auth/register", json=values)
    logged_in = client.post("/api/auth/login", json=values)

    for response in (registered, logged_in):
        me = get_me(client, response.json()["access_token"])
        assert me.json() == {"email": "new@example.com"}


@pytest.mark.parametrize(
    "changes",
    [
        {"password": "wrong horse"},
        {"password": "Correct Horse"},
        {"password": "short"},
        {"password": ""},
        {"email": "unknown@example.com"},
    ],
)
def test_a_wrong_email_or_password_gives_401(client, owner, changes):
    response = login(client, **changes)

    assert response.status_code == 401
    assert response.json() == WRONG


def test_the_password_of_another_user_does_not_work(client, session, owner):
    save(session, new_user(password_hash=hash_password("other password")))

    assert login(client, password="other password").status_code == 401


@pytest.mark.parametrize("password_hash", ["!", "", "not a real hash"])
def test_a_user_without_a_real_hash_cannot_log_in(client, session, password_hash):
    save(session, new_user(email=EMAIL, password_hash=password_hash))

    for password in (PASSWORD, password_hash):
        response = login(client, password=password)
        assert response.status_code == 401
        assert response.json() == WRONG


@pytest.mark.parametrize(
    ("values", "field"),
    [
        ({"email": EMAIL}, "password"),
        ({"password": PASSWORD}, "email"),
        ({"email": "owner", "password": PASSWORD}, "email"),
        ({"email": EMAIL, "password": PASSWORD * 10}, "password"),
    ],
)
def test_invalid_input_gives_422_without_the_password(client, owner, values, field):
    response = client.post("/api/auth/login", json=values)

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"] == ["body", field]
    assert PASSWORD not in response.text


def test_no_response_contains_the_password_or_its_hash(client, owner):
    right = login(client)
    responses = [
        right,
        login(client, password="wrong horse"),
        get_me(client, right.json()["access_token"]),
        client.post("/api/auth/register", json={"email": EMAIL, "password": PASSWORD}),
    ]

    assert [response.status_code for response in responses] == [200, 401, 200, 409]
    for response in responses:
        assert PASSWORD not in response.text
        assert "argon2" not in response.text
