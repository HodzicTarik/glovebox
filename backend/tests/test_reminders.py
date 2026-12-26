"""Who gets a reminder, and what is saved after it was sent.

In all tests, today is 24 December 2026.
"""

from datetime import date, timedelta

import pytest
from helpers import (
    MISSING_ID,
    all_rows,
    ids,
    new_item,
    new_reading,
    new_service,
    new_user,
    new_vehicle,
    save,
)
from sqlalchemy import select

from app.models import SentReminder, ServiceItem, User
from app.seed import DEMO_EMAIL, seed

URL = "/api/n8n/reminders"


@pytest.fixture(autouse=True)
def set_today(today) -> None:
    """Set the day for every test in this file."""


@pytest.fixture
def user(session) -> User:
    """An owner with an address that isn't an example, unlike in conftest.py."""
    return save(session, new_user(email="owner@owner.test"))


def new_expiry_item(vehicle, expiry_date: date | None, name="Registration"):
    return new_item(vehicle, name=name, kind="expiry", expiry_date=expiry_date)


def get_emails(client) -> list[dict]:
    response = client.get(URL)
    assert response.status_code == 200
    return response.json()


def get_new(client) -> list[tuple[int, str]]:
    """Return the item and the stage of every new reminder."""
    return [
        (reminder["item_id"], reminder["stage"])
        for email in get_emails(client)
        for reminder in email["reminders"]
    ]


def send_all(client) -> None:
    """Do what n8n does after the emails went out."""
    for email in get_emails(client):
        response = client.post(f"{URL}/sent", json={"reminders": email["reminders"]})
        assert response.status_code == 204
        assert response.content == b""


def test_without_anything_due_the_list_is_empty(n8n_client, session, vehicle, today):
    save(session, new_expiry_item(vehicle, today + timedelta(days=31)))

    assert get_emails(n8n_client) == []


def test_an_email_has_an_address_the_texts_and_the_reminders(
    n8n_client, session, vehicle, today
):
    pads = save(session, new_item(vehicle, name="Brake pads", interval_km=30_000))
    service = save(session, new_service(vehicle, mileage=55_500))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=pads.id))
    save(session, new_reading(vehicle, reading_date=today, mileage=85_000))
    insurance = save(session, new_expiry_item(vehicle, date(2026, 12, 23)))

    (email,) = get_emails(n8n_client)

    assert email["to"] == "owner@owner.test"
    assert email["subject"] == "1 item overdue, 1 due soon"
    assert "Expired 1 day ago, on 23 Dec 2026" in email["text"]
    assert "500\u00a0km left, due at 85,500\u00a0km" in email["text"]
    assert email["html"].startswith("<!doctype html>")
    # The overdue item comes first, although it was added later.
    assert email["reminders"] == [
        {
            "item_id": insurance.id,
            "stage": "overdue",
            "due_date": "2026-12-23",
            "due_mileage": None,
        },
        {
            "item_id": pads.id,
            "stage": "due_soon",
            "due_date": None,
            "due_mileage": 85_500,
        },
    ]


def test_every_item_is_mentioned_once_per_stage(
    n8n_client, session, vehicle, monkeypatch
):
    item = save(session, new_expiry_item(vehicle, date(2027, 1, 13)))
    sent = []

    # From the day before it becomes due soon until after it expired.
    day = date(2026, 12, 13)
    while day <= date(2027, 1, 20):
        monkeypatch.setattr("app.dates.today", lambda day=day: day)
        sent += [(day, *reminder) for reminder in get_new(n8n_client)]
        send_all(n8n_client)
        day += timedelta(days=1)

    assert sent == [
        (date(2026, 12, 14), item.id, "due_soon"),
        (date(2027, 1, 14), item.id, "overdue"),
    ]


def test_without_being_saved_as_sent_a_reminder_stays_in_the_list(
    n8n_client, session, vehicle, today
):
    item = save(session, new_expiry_item(vehicle, today))
    rows = all_rows(session)

    for _ in range(2):
        assert get_new(n8n_client) == [(item.id, "due_soon")]

    assert all_rows(session) == rows


def test_an_item_that_was_never_due_soon_is_only_overdue(
    n8n_client, session, vehicle, today
):
    item = save(session, new_expiry_item(vehicle, today - timedelta(days=400)))

    assert get_new(n8n_client) == [(item.id, "overdue")]
    send_all(n8n_client)
    assert get_new(n8n_client) == []


def test_other_statuses_and_deleted_items_need_no_reminder(
    n8n_client, user_client, session, vehicle, today
):
    ok = save(session, new_expiry_item(vehicle, today + timedelta(days=100)))
    unknown = save(session, new_expiry_item(vehicle, None, name="Insurance"))
    without_interval = save(session, new_item(vehicle, name="Tires"))
    service = save(session, new_service(vehicle))
    save(
        session,
        ServiceItem(service_id=service.id, maintenance_item_id=without_interval.id),
    )
    deleted = save(session, new_expiry_item(vehicle, today, name="Vignette"))
    items_url = f"/api/vehicles/{vehicle.id}/items"
    assert user_client.delete(f"{items_url}/{deleted.id}").status_code == 204

    items = user_client.get(items_url).json()
    assert {item["id"]: item["status"] for item in items} == {
        ok.id: "ok",
        unknown.id: "unknown",
        without_interval.id: "none",
    }
    assert get_emails(n8n_client) == []


def test_a_renewed_item_gets_a_new_reminder(n8n_client, user_client, session, vehicle):
    item = save(session, new_expiry_item(vehicle, date(2026, 12, 23)))
    send_all(n8n_client)
    assert get_new(n8n_client) == []

    response = user_client.put(
        f"/api/vehicles/{vehicle.id}/items/{item.id}",
        json={"name": item.name, "kind": "expiry", "expiry_date": "2027-01-10"},
    )

    assert response.status_code == 200
    assert get_new(n8n_client) == [(item.id, "due_soon")]


def test_a_new_service_or_interval_leads_to_a_new_reminder(
    n8n_client, user_client, session, vehicle
):
    item = save(session, new_item(vehicle, interval_months=1))
    url = f"/api/vehicles/{vehicle.id}"

    def log_service(day: str) -> None:
        values = {"date": day, "mileage": 50_000, "item_ids": [item.id]}
        assert user_client.post(f"{url}/services", json=values).status_code == 201

    log_service("2026-11-01")
    assert get_new(n8n_client) == [(item.id, "overdue")]
    send_all(n8n_client)
    assert get_new(n8n_client) == []

    log_service("2026-12-01")
    assert get_new(n8n_client) == [(item.id, "due_soon")]
    send_all(n8n_client)
    assert get_new(n8n_client) == []

    values = {"name": item.name, "kind": "regular", "interval_km": 500}
    response = user_client.put(f"{url}/items/{item.id}", json=values)
    assert response.status_code == 200
    assert get_new(n8n_client) == [(item.id, "due_soon")]


def test_a_second_reason_for_the_same_status_is_not_new(n8n_client, session, vehicle):
    item = save(session, new_item(vehicle, interval_months=12, interval_km=10_000))
    service = save(
        session, new_service(vehicle, service_date=date(2026, 1, 10), mileage=50_000)
    )
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item.id))
    save(session, new_reading(vehicle, reading_date=date(2026, 12, 1), mileage=55_000))
    (email,) = get_emails(n8n_client)
    assert "17 days left" in email["text"]
    assert "(estimated)" not in email["text"]
    send_all(n8n_client)

    # Now the kilometers alone would lead to the same status.
    save(session, new_reading(vehicle, reading_date=date(2026, 12, 24), mileage=59_500))

    assert get_new(n8n_client) == []


def test_an_owner_gets_one_email_about_all_vehicles(n8n_client, session, user, today):
    cars = [
        save(session, new_vehicle(user, model=model))
        for model in ("First", "Second", "Third")
    ]
    save(session, new_expiry_item(cars[0], today))
    save(session, new_expiry_item(cars[1], today + timedelta(days=100)))
    save(session, new_expiry_item(cars[2], today - timedelta(days=1)))

    (email,) = get_emails(n8n_client)

    assert email["subject"] == "1 item overdue, 1 due soon"
    assert email["text"].index("Toyota First") < email["text"].index("Toyota Third")
    assert "Toyota Second" not in email["text"]


def test_a_vehicle_without_a_new_reminder_is_not_mentioned(
    n8n_client, session, user, today
):
    first, second = (
        save(session, new_vehicle(user, model=model)) for model in ("First", "Second")
    )
    save(session, new_expiry_item(first, today))
    send_all(n8n_client)
    item = save(session, new_expiry_item(second, today))

    (email,) = get_emails(n8n_client)

    assert [reminder["item_id"] for reminder in email["reminders"]] == [item.id]
    assert "Toyota First" not in email["text"]


def test_every_owner_gets_only_their_own_vehicles(n8n_client, session, user, today):
    other = save(session, new_user(email="other@owner.test"))
    save(session, new_expiry_item(save(session, new_vehicle(user, model="A")), today))
    save(session, new_expiry_item(save(session, new_vehicle(other, model="B")), today))

    first, second = get_emails(n8n_client)

    assert (first["to"], second["to"]) == ("owner@owner.test", "other@owner.test")
    assert "Toyota A" in first["text"] and "Toyota B" not in first["text"]
    assert "Toyota B" in second["text"] and "Toyota A" not in second["text"]

    # The first email went out and the second one failed.
    response = n8n_client.post(f"{URL}/sent", json={"reminders": first["reminders"]})
    assert response.status_code == 204
    assert get_emails(n8n_client) == [second]


# Addresses


@pytest.mark.parametrize(
    ("email", "gets_emails"),
    [
        ("a@example.com", False),
        ("a@example.org", False),
        ("a@example.net", False),
        ("a@mail.example.com", False),
        ("a@garage.example", False),
        ("a@myexample.com", True),
        ("a@example.com.owner.test", True),
        ("example.com@owner.test", True),
        ("a@example.de", True),
    ],
)
def test_example_addresses_never_get_an_email(
    n8n_client, session, today, email, gets_emails
):
    owner = save(session, new_user(email=email))
    save(session, new_expiry_item(save(session, new_vehicle(owner)), today))

    assert [each["to"] for each in get_emails(n8n_client)] == [email] * gets_emails


def test_the_demo_user_never_gets_an_email(n8n_client, session, today):
    seed(session, today, "demo password")
    session.flush()

    assert get_emails(n8n_client) == []

    # With another address, the same cars need the reminders from the spec.
    demo = session.scalars(select(User).where(User.email == DEMO_EMAIL)).one()
    demo.email = "demo@owner.test"
    session.flush()
    (email,) = get_emails(n8n_client)
    assert email["subject"] == "2 items overdue, 4 due soon"
    assert "About 500\u00a0km left, due at 85,500\u00a0km (estimated)" in email["text"]


# Saving what was sent


def test_the_same_call_twice_saves_every_reminder_once(
    n8n_client, session, vehicle, today
):
    item = save(session, new_expiry_item(vehicle, today))
    reminder = {
        "item_id": item.id,
        "stage": "due_soon",
        "due_date": "2026-12-24",
        "due_mileage": None,
    }

    for reminders in ([reminder], [reminder], [reminder, reminder]):
        response = n8n_client.post(f"{URL}/sent", json={"reminders": reminders})
        assert response.status_code == 204

    saved = session.scalars(select(SentReminder)).one()
    assert (saved.maintenance_item_id, saved.stage) == (item.id, "due_soon")
    assert (saved.due_date, saved.due_mileage) == (today, None)


def test_the_api_saves_what_the_email_said(n8n_client, session, vehicle, today):
    item = save(session, new_expiry_item(vehicle, today))
    (email,) = get_emails(n8n_client)

    # The owner renews it while the email is on its way.
    item.expiry_date = today + timedelta(days=10)
    session.flush()
    n8n_client.post(f"{URL}/sent", json={"reminders": email["reminders"]})

    assert session.scalars(select(SentReminder)).one().due_date == today
    assert get_new(n8n_client) == [(item.id, "due_soon")]


def test_items_that_are_gone_are_ignored(n8n_client, session, vehicle, today):
    item = save(session, new_expiry_item(vehicle, today))
    values = {"stage": "due_soon", "due_date": "2026-12-24", "due_mileage": None}

    for item_ids in ([MISSING_ID], [MISSING_ID, item.id], []):
        reminders = [{"item_id": each, **values} for each in item_ids]
        response = n8n_client.post(f"{URL}/sent", json={"reminders": reminders})
        assert response.status_code == 204

    assert session.scalars(select(SentReminder.maintenance_item_id)).all() == [item.id]


@pytest.mark.parametrize(
    "change",
    [
        {"stage": "ok"},
        {"stage": None},
        {"item_id": 0},
        {"item_id": 2_147_483_648},
        {"due_date": None},
        {"due_date": "tomorrow"},
        {"due_mileage": -1},
        {"due_mileage": 2_147_483_648},
    ],
    ids=str,
)
def test_invalid_input_saves_nothing(n8n_client, session, vehicle, today, change):
    item = save(session, new_expiry_item(vehicle, today))
    valid = {
        "item_id": item.id,
        "stage": "due_soon",
        "due_date": "2026-12-24",
        "due_mileage": None,
    }

    response = n8n_client.post(
        f"{URL}/sent", json={"reminders": [valid, valid | change]}
    )

    assert response.status_code == 422
    assert ids(session, SentReminder) == set()


@pytest.mark.parametrize("field", ["item_id", "stage", "due_date", "due_mileage"])
def test_every_field_is_required(n8n_client, session, vehicle, today, field):
    item = save(session, new_expiry_item(vehicle, today))
    values = {
        "item_id": item.id,
        "stage": "due_soon",
        "due_date": "2026-12-24",
        "due_mileage": 1,
    }
    del values[field]

    for body in ({"reminders": [values]}, {}):
        assert n8n_client.post(f"{URL}/sent", json=body).status_code == 422
    assert ids(session, SentReminder) == set()
