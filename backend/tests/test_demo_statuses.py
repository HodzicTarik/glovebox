"""The demo cars have the statuses from the phase 2 spec.

The tables are in specs/2026-12-23-database-schema/requirements.md.
"""

from datetime import date

import pytest
from helpers import login_header
from sqlalchemy import select

from app.models import User
from app.seed import DEMO_EMAIL, seed

GOLF = {
    "Engine oil and filter": "ok",
    "Air filter": "none",
    "Cabin filter": "due_soon",
    "Timing belt and water pump": "unknown",
    "Brake fluid": "overdue",
    "Brake pads": "due_soon",
    "Tires": "unknown",
    "Registration": "due_soon",
    "Insurance": "ok",
    "Motorway vignette": "overdue",
}
YARIS = {
    "Engine oil and filter": "unknown",
    "Air filter": "unknown",
    "Cabin filter": "unknown",
    "Timing belt and water pump": "unknown",
    "Brake fluid": "ok",
    "Brake pads": "due_soon",
    "Tires": "unknown",
    "Registration": "unknown",
    "Insurance": "ok",
}


@pytest.mark.parametrize(
    "day",
    [
        date(2026, 12, 24),
        date(2027, 1, 1),
        date(2026, 3, 31),
        date(2027, 2, 28),
        date(2028, 2, 29),
        date(2027, 7, 15),
        date(2026, 10, 31),
    ],
    ids=str,
)
def test_the_demo_cars_have_the_statuses_from_the_spec(
    client, session, monkeypatch, day
):
    monkeypatch.setattr("app.dates.today", lambda: day)
    seed(session, day, "demo password")
    user = session.scalars(select(User).where(User.email == DEMO_EMAIL)).one()
    client.headers.update(login_header(user))

    golf, yaris = client.get("/api/vehicles").json()
    golf_items, yaris_items = (
        {
            item["name"]: item
            for item in client.get(f"/api/vehicles/{car['id']}/items").json()
        }
        for car in (golf, yaris)
    )

    # The deleted wiper blades are not in the list.
    assert {name: item["status"] for name, item in golf_items.items()} == GOLF
    assert {name: item["status"] for name, item in yaris_items.items()} == YARIS

    assert golf["mileage"]["today"] == pytest.approx(85_000, abs=5)
    assert yaris["mileage"]["today"] is None
    estimated = {name for name, item in golf_items.items() if item["is_estimated"]}
    assert estimated == {"Engine oil and filter", "Brake pads"}
    assert not any(item["is_estimated"] for item in yaris_items.values())
    # "about 20 days left" and "overdue by about a month"
    assert golf_items["Cabin filter"]["days_left"] == pytest.approx(20, abs=3)
    assert golf_items["Brake fluid"]["days_left"] == pytest.approx(-30, abs=3)
