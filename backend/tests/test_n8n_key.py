"""The key of n8n opens only the endpoints for n8n, and nothing else opens them."""

import re

import pytest
from helpers import get_all_routes, login_header
from starlette.exceptions import HTTPException

from app.auth import check_n8n_key
from app.config import Settings, settings


def call_every_route(client, for_n8n: bool, headers: dict[str, str]) -> dict:
    """Return the answer of every route that is for n8n, or of all others."""
    return {
        (method, path): client.request(
            method, re.sub(r"{[^}]+}", "1", path), headers=headers
        )
        for method, path in sorted(get_all_routes())
        if path.startswith("/api/n8n/") == for_n8n
    }


def assert_all_refused(client, headers: dict[str, str]) -> None:
    answers = call_every_route(client, for_n8n=True, headers=headers)
    assert {
        ("GET", "/api/n8n/reminders"),
        ("POST", "/api/n8n/reminders/sent"),
        ("GET", "/api/n8n/mileage-requests"),
        ("POST", "/api/n8n/mileage-requests/sent"),
    } == answers.keys()
    for route, response in answers.items():
        assert response.status_code == 401, route
        assert response.json() == {"detail": "Not authenticated"}


def test_the_right_key_opens_the_endpoints(n8n_client):
    assert n8n_client.get("/api/n8n/reminders").status_code == 200


@pytest.mark.parametrize(
    "key", [None, "", "wrong", settings.n8n_api_key[:-1], settings.n8n_api_key + "x"]
)
def test_a_missing_or_wrong_key_gives_401(client, key):
    assert_all_refused(client, {} if key is None else {"X-API-Key": key})


def test_a_key_with_unusual_characters_gives_401(client):
    assert_all_refused(client, {"X-API-Key": "schlüssel".encode()})


def test_a_login_does_not_open_the_endpoints(client, user):
    assert_all_refused(client, login_header(user))


def test_the_key_as_a_login_token_does_not_open_the_endpoints(client):
    assert_all_refused(client, {"Authorization": f"Bearer {settings.n8n_api_key}"})


@pytest.mark.parametrize("key", [None, "", settings.n8n_api_key])
def test_without_a_key_in_the_settings_everyone_gets_401(client, monkeypatch, key):
    monkeypatch.setattr(settings, "n8n_api_key", "")

    assert_all_refused(client, {} if key is None else {"X-API-Key": key})


def test_an_empty_key_never_matches_empty_settings(monkeypatch):
    monkeypatch.setattr(settings, "n8n_api_key", "")

    # FastAPI already refuses an empty header, so this calls the check directly.
    with pytest.raises(HTTPException) as error:
        check_n8n_key("")
    assert error.value.status_code == 401


def test_the_key_changes_nothing_on_other_endpoints(client):
    without = call_every_route(client, for_n8n=False, headers={})
    with_key = call_every_route(
        client, for_n8n=False, headers={"X-API-Key": settings.n8n_api_key}
    )

    assert without[("GET", "/api/vehicles")].status_code == 401
    assert {route: each.status_code for route, each in with_key.items()} == {
        route: each.status_code for route, each in without.items()
    }


def test_the_api_starts_without_the_key(monkeypatch):
    monkeypatch.delenv("N8N_API_KEY")

    # Without the file, so the result doesn't depend on backend/.env.
    assert Settings(_env_file=None).n8n_api_key == ""
