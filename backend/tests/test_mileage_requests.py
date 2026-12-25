"""Who is asked for the mileage, and what is saved after the email was sent.

In all tests, today is 24 December 2026, unless a test sets another day.
"""

from datetime import date, timedelta

import pytest
from helpers import (
    MISSING_ID,
    all_rows,
    new_reading,
    new_service,
    new_user,
    new_vehicle,
    save,
)

from app.models import User
from app.seed import seed

URL = "/api/n8n/mileage-requests"


@pytest.fixture(autouse=True)
def set_today(today) -> None:
    """Set the day for every test in this file."""


@pytest.fixture
def user(session) -> User:
    """An owner with an address that isn't an example, unlike in conftest.py."""
    return save(session, new_user(email="owner@owner.test"))


def get_emails(client) -> list[dict]:
    response = client.get(URL)
    assert response.status_code == 200
    return response.json()


def get_vehicle_ids(client) -> list[int]:
    emails = get_emails(client)
    return [vehicle_id for email in emails for vehicle_id in email["vehicle_ids"]]


def send(client, vehicle_ids: list[int]) -> None:
    """Do what n8n does after an email went out."""
    response = client.post(f"{URL}/sent", json={"vehicle_ids": vehicle_ids})
    assert response.status_code == 204
    assert response.content == b""


# Which vehicles


@pytest.mark.parametrize(
    ("last_entry", "is_asked"),
    [
        (date(2026, 12, 24), False),
        # 14 and 15 days ago
        (date(2026, 12, 10), False),
        (date(2026, 12, 9), True),
        # More than 60 days ago, so today's mileage can't be calculated.
        (date(2026, 10, 15), True),
        (date(2024, 1, 1), True),
    ],
    ids=str,
)
@pytest.mark.parametrize("kind", ["reading", "service"])
def test_a_vehicle_is_asked_about_after_more_than_14_days(
    n8n_client, session, vehicle, kind, last_entry, is_asked
):
    if kind == "reading":
        save(session, new_reading(vehicle, reading_date=last_entry))
    else:
        save(session, new_service(vehicle, service_date=last_entry))

    assert get_vehicle_ids(n8n_client) == [vehicle.id] * is_asked


@pytest.mark.parametrize("newer", ["reading", "service"])
def test_the_newer_one_of_an_entry_and_a_service_counts(
    n8n_client, session, vehicle, newer
):
    days = {"reading": date(2026, 10, 1), "service": date(2026, 10, 1)}
    days[newer] = date(2026, 12, 20)
    save(session, new_reading(vehicle, reading_date=days["reading"]))
    save(session, new_service(vehicle, service_date=days["service"]))

    assert get_emails(n8n_client) == []


def test_a_vehicle_without_any_entry_is_asked_about(n8n_client, vehicle):
    (email,) = get_emails(n8n_client)

    assert email["vehicle_ids"] == [vehicle.id]
    assert "Volkswagen Golf (W-12345A)\nNo mileage yet" in email["text"]


def test_an_email_has_an_address_the_texts_and_the_vehicles(
    n8n_client, session, vehicle
):
    save(session, new_reading(vehicle, reading_date=date(2026, 9, 1), mileage=80_000))
    save(session, new_service(vehicle, service_date=date(2026, 9, 3), mileage=80_100))

    (email,) = get_emails(n8n_client)

    assert email.keys() == {"to", "subject", "text", "html", "vehicle_ids"}
    assert email["to"] == "owner@owner.test"
    assert email["subject"] == "Please enter your mileage"
    assert "Last entry: 80,100\u00a0km on 3 Sep 2026" in email["text"]
    assert email["html"].startswith("<!doctype html>")
    assert email["vehicle_ids"] == [vehicle.id]


# Once in a calendar month


@pytest.mark.parametrize(
    ("asked_on", "today", "is_asked"),
    [
        (None, date(2026, 12, 1), True),
        # The same month
        (date(2026, 12, 1), date(2026, 12, 1), False),
        (date(2026, 12, 1), date(2026, 12, 31), False),
        # The next month, also after a run that was late or made up for
        (date(2026, 12, 1), date(2027, 1, 1), True),
        (date(2026, 12, 31), date(2027, 1, 1), True),
        (date(2026, 12, 3), date(2027, 1, 2), True),
        # The same month of another year
        (date(2025, 12, 24), date(2026, 12, 24), True),
    ],
    ids=str,
)
def test_a_vehicle_is_asked_about_once_in_a_calendar_month(
    n8n_client, session, vehicle, monkeypatch, asked_on, today, is_asked
):
    monkeypatch.setattr("app.dates.today", lambda: today)
    vehicle.mileage_requested_on = asked_on
    session.flush()

    assert get_vehicle_ids(n8n_client) == [vehicle.id] * is_asked


def test_every_month_without_an_entry_brings_one_email(
    n8n_client, session, vehicle, monkeypatch
):
    save(session, new_reading(vehicle, reading_date=date(2026, 9, 20)))
    asked = []

    # As if the workflow ran every day, not only on the 1st.
    day = date(2026, 10, 1)
    while day <= date(2027, 1, 31):
        monkeypatch.setattr("app.dates.today", lambda day=day: day)
        if vehicle_ids := get_vehicle_ids(n8n_client):
            asked.append(day)
            send(n8n_client, vehicle_ids)
        day += timedelta(days=1)

    # On 1 October, the last entry is only 11 days old.
    assert asked == [
        date(2026, 10, 5),
        date(2026, 11, 1),
        date(2026, 12, 1),
        date(2027, 1, 1),
    ]


def test_without_being_saved_as_sent_a_request_stays_in_the_list(
    n8n_client, session, vehicle
):
    rows = all_rows(session)

    for _ in range(2):
        assert get_vehicle_ids(n8n_client) == [vehicle.id]

    assert all_rows(session) == rows


# Several vehicles and owners


def test_an_owner_gets_one_email_about_all_vehicles_without_a_new_entry(
    n8n_client, session, user
):
    old, new, empty, asked = (
        save(session, new_vehicle(user, model=model))
        for model in ("Old", "New", "Empty", "Asked")
    )
    save(session, new_reading(old, reading_date=date(2026, 11, 1)))
    save(session, new_reading(new, reading_date=date(2026, 12, 20)))
    asked.mileage_requested_on = date(2026, 12, 1)
    session.flush()

    (email,) = get_emails(n8n_client)

    assert email["vehicle_ids"] == [old.id, empty.id]
    assert email["text"].index("Toyota Old") < email["text"].index("Toyota Empty")
    for model in ("New", "Asked"):
        assert f"Toyota {model}" not in email["text"]
        assert f"Toyota {model}" not in email["html"]


def test_an_owner_without_a_vehicle_gets_no_email(n8n_client, user):
    assert get_emails(n8n_client) == []


def test_if_one_email_fails_only_that_owner_is_asked_again(n8n_client, session, user):
    other = save(session, new_user(email="other@owner.test"))
    first_car = save(session, new_vehicle(user, model="A"))
    second_car = save(session, new_vehicle(other, model="B"))

    first, second = get_emails(n8n_client)
    assert (first["to"], second["to"]) == ("owner@owner.test", "other@owner.test")
    assert first["vehicle_ids"] == [first_car.id]
    assert second["vehicle_ids"] == [second_car.id]
    assert "Toyota B" not in first["text"]
    assert "Toyota A" not in second["text"]

    send(n8n_client, first["vehicle_ids"])

    assert get_emails(n8n_client) == [second]


@pytest.mark.parametrize(
    ("email", "gets_emails"),
    [
        ("a@example.com", False),
        ("a@mail.example.org", False),
        ("a@garage.example", False),
        ("a@myexample.com", True),
    ],
)
def test_example_addresses_are_never_asked(n8n_client, session, email, gets_emails):
    save(session, new_vehicle(save(session, new_user(email=email))))

    assert [each["to"] for each in get_emails(n8n_client)] == [email] * gets_emails


def test_the_demo_user_is_never_asked(n8n_client, session, today):
    seed(session, today, "demo password")
    session.flush()

    assert get_emails(n8n_client) == []


# Saving who was asked


def test_only_the_vehicles_of_the_call_are_saved_as_asked(n8n_client, session, user):
    first, second, other = (save(session, new_vehicle(user)) for _ in range(3))
    first.mileage_requested_on = date(2026, 11, 1)
    session.flush()

    # The same call can be sent twice, and an id can be in it twice.
    for vehicle_ids in ([first.id, second.id], [second.id, second.id], []):
        send(n8n_client, vehicle_ids)

    session.expire_all()
    assert first.mileage_requested_on == date(2026, 12, 24)
    assert second.mileage_requested_on == date(2026, 12, 24)
    assert other.mileage_requested_on is None


def test_a_deleted_vehicle_is_ignored(n8n_client, user_client, session, user):
    deleted, kept = (save(session, new_vehicle(user)) for _ in range(2))
    deleted_id = deleted.id
    assert user_client.delete(f"/api/vehicles/{deleted_id}").status_code == 204

    send(n8n_client, [deleted_id, MISSING_ID, kept.id])

    session.expire_all()
    assert kept.mileage_requested_on == date(2026, 12, 24)


@pytest.mark.parametrize(
    "body",
    [
        {},
        {"vehicle_ids": None},
        {"vehicle_ids": 1},
        {"vehicle_ids": [0]},
        {"vehicle_ids": [2_147_483_648]},
        {"vehicle_ids": ["one"]},
        {"vehicle_ids": [1.5]},
        {"vehicle_ids": [None]},
    ],
    ids=str,
)
def test_invalid_input_gives_422(n8n_client, body):
    assert n8n_client.post(f"{URL}/sent", json=body).status_code == 422


def test_one_invalid_id_saves_nothing(n8n_client, session, vehicle):
    response = n8n_client.post(f"{URL}/sent", json={"vehicle_ids": [vehicle.id, 0]})

    assert response.status_code == 422
    session.expire_all()
    assert vehicle.mileage_requested_on is None
