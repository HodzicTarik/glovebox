from datetime import date, timedelta

import pytest
from helpers import new_item, new_reading, new_service, save

from app.mileage import Entry, VehicleMileage
from app.models import MaintenanceItem, Service, ServiceItem
from app.status import ItemStatus, calculate_status

# The day of all examples in the spec.
TODAY = date(2026, 12, 24)
# The first example under "Today's mileage" in the spec.
ESTIMATED = VehicleMileage(Entry(83_520, date(2026, 12, 14)), 83_920, True)
# The last entry is 75 days old, so today's mileage can't be calculated.
TOO_OLD = VehicleMileage(Entry(121_000, date(2026, 10, 10)), None, False)


def calculate(
    done: tuple[date, int] | None = None,
    mileage: VehicleMileage = ESTIMATED,
    kind: str = "regular",
    **fields,
) -> ItemStatus:
    """Calculate the status of an item that was done on this date and mileage."""
    last_done = Entry(done[1], done[0]) if done else None
    item = MaintenanceItem(name="Something", kind=kind, **fields)
    return calculate_status(item, last_done, mileage, TODAY)


# The rules, without the database


@pytest.mark.parametrize(
    ("km", "months", "done_at", "due", "left", "status", "is_estimated"),
    [
        (None, None, 75_000, (None, None), (None, None), "none", False),
        (10_000, None, 74_921, (84_921, None), (1_001, None), "ok", True),
        (10_000, None, 74_920, (84_920, None), (1_000, None), "due_soon", True),
        (10_000, None, 73_920, (83_920, None), (0, None), "due_soon", True),
        (10_000, None, 73_919, (83_919, None), (-1, None), "overdue", True),
        (
            10_000,
            12,
            73_000,
            (83_000, date(2027, 6, 24)),
            (-920, 182),
            "overdue",
            True,
        ),
        # Only the date leads to this one.
        (
            15_000,
            6,
            75_000,
            (90_000, date(2026, 12, 24)),
            (6_080, 0),
            "due_soon",
            False,
        ),
    ],
)
def test_the_examples_with_a_mileage(
    km, months, done_at, due, left, status, is_estimated
):
    done = (date(2026, 6, 24), done_at)

    assert calculate(done, interval_km=km, interval_months=months) == ItemStatus(
        status=status,
        is_estimated=is_estimated,
        last_done_on=done[0],
        last_done_mileage=done_at,
        due_mileage=due[0],
        due_date=due[1],
        km_left=left[0],
        days_left=left[1],
    )


@pytest.mark.parametrize(
    ("done_on", "due_date", "days_left", "status"),
    [
        (date(2026, 1, 24), date(2027, 1, 24), 31, "ok"),
        (date(2026, 1, 23), date(2027, 1, 23), 30, "due_soon"),
        (date(2025, 12, 24), TODAY, 0, "due_soon"),
        (date(2025, 12, 23), date(2026, 12, 23), -1, "overdue"),
    ],
)
def test_the_examples_with_12_months(done_on, due_date, days_left, status):
    result = calculate((done_on, 70_000), interval_months=12)

    assert (result.due_date, result.days_left) == (due_date, days_left)
    assert (result.status, result.is_estimated) == (status, False)
    assert (result.due_mileage, result.km_left) == (None, None)


@pytest.mark.parametrize(
    ("expiry_date", "days_left", "status"),
    [
        (date(2027, 1, 24), 31, "ok"),
        (date(2027, 1, 23), 30, "due_soon"),
        (TODAY, 0, "due_soon"),
        (date(2026, 12, 23), -1, "overdue"),
        (None, None, "unknown"),
    ],
)
@pytest.mark.parametrize("mileage", [ESTIMATED, TOO_OLD, VehicleMileage()])
def test_an_expiry_item_only_depends_on_its_date(
    mileage, expiry_date, days_left, status
):
    result = calculate(None, mileage, kind="expiry", expiry_date=expiry_date)

    assert result == ItemStatus(
        status=status,
        is_estimated=False,
        last_done_on=None,
        last_done_mileage=None,
        due_date=expiry_date,
        due_mileage=None,
        days_left=days_left,
        km_left=None,
    )


@pytest.mark.parametrize(
    ("due_mileage", "due_date", "status"),
    [
        (120_500, None, "overdue"),
        (121_500, None, "due_soon"),
        (133_000, None, "unknown"),
        (133_000, date(2027, 1, 10), "due_soon"),
        (133_000, date(2027, 7, 10), "unknown"),
        (None, date(2027, 7, 10), "ok"),
        # The limits, and a date that has passed
        (120_999, None, "overdue"),
        (121_000, None, "due_soon"),
        (122_000, None, "due_soon"),
        (122_001, None, "unknown"),
        (133_000, date(2026, 12, 23), "overdue"),
    ],
)
def test_the_examples_when_the_mileage_cannot_be_calculated(
    due_mileage, due_date, status
):
    # The item was done one year before the due date, and 30,000 km before the
    # due mileage.
    done_on = due_date.replace(year=due_date.year - 1) if due_date else TODAY
    done_at = due_mileage - 30_000 if due_mileage else 100_000

    result = calculate(
        (done_on, done_at),
        TOO_OLD,
        interval_km=30_000 if due_mileage else None,
        interval_months=12 if due_date else None,
    )

    assert (result.status, result.is_estimated) == (status, False)
    assert (result.due_mileage, result.due_date) == (due_mileage, due_date)
    assert result.km_left is None


@pytest.mark.parametrize("mileage", [ESTIMATED, TOO_OLD, VehicleMileage()])
@pytest.mark.parametrize(
    "intervals",
    [
        {},
        {"interval_km": 10_000},
        {"interval_months": 12},
        {"interval_km": 10_000, "interval_months": 12},
    ],
)
def test_an_item_that_was_never_done_is_unknown(mileage, intervals):
    empty = [None] * 6

    assert calculate(None, mileage, **intervals) == ("unknown", False, *empty)


@pytest.mark.parametrize("mileage", [ESTIMATED, TOO_OLD])
@pytest.mark.parametrize("done_on", [TODAY, date(2010, 1, 1)])
def test_an_item_without_an_interval_is_none_as_soon_as_it_was_done(mileage, done_on):
    result = calculate((done_on, 10), mileage)

    assert (result.status, result.is_estimated) == ("none", False)
    assert (result.last_done_on, result.last_done_mileage) == (done_on, 10)


@pytest.mark.parametrize(
    ("done_at", "done_on", "status", "is_estimated"),
    [
        # Both are fine.
        (80_000, date(2026, 12, 1), "ok", True),
        # Only the mileage, only the date, or both are due soon.
        (74_000, date(2026, 12, 1), "due_soon", True),
        (80_000, date(2026, 1, 1), "due_soon", False),
        (74_000, date(2026, 1, 1), "due_soon", True),
        # The worse one counts.
        (73_000, date(2026, 1, 1), "overdue", True),
        (74_000, date(2025, 12, 1), "overdue", False),
        (73_000, date(2025, 12, 1), "overdue", True),
    ],
)
def test_with_both_intervals_the_first_one_counts(
    done_at, done_on, status, is_estimated
):
    result = calculate((done_on, done_at), interval_km=10_000, interval_months=12)

    assert (result.status, result.is_estimated) == (status, is_estimated)


def test_a_status_without_an_estimate_is_not_estimated():
    mileage = VehicleMileage(Entry(83_920, TODAY), 83_920, False)

    result = calculate((TODAY, 74_000), mileage, interval_km=10_000)

    assert (result.status, result.km_left) == ("due_soon", 80)
    assert result.is_estimated is False


def test_the_due_date_moves_to_the_last_day_of_a_shorter_month():
    result = calculate((date(2026, 8, 31), 80_000), interval_months=6)

    assert result.due_date == date(2027, 2, 28)


# The response of the API


def add_service(session, vehicle, day: date, mileage: int, *items) -> Service:
    service = save(session, new_service(vehicle, service_date=day, mileage=mileage))
    for item in items:
        save(session, ServiceItem(service_id=service.id, maintenance_item_id=item.id))
    return service


def get_items(client, vehicle) -> dict[str, dict]:
    response = client.get(f"/api/vehicles/{vehicle.id}/items")
    assert response.status_code == 200
    return {item["name"]: item for item in response.json()}


def test_the_example_of_a_response(user_client, session, vehicle, today):
    item = save(session, new_item(vehicle, name="Brake pads", interval_km=30_000))
    add_service(session, vehicle, date(2024, 11, 24), 55_500, item)
    add_service(session, vehicle, date(2026, 1, 13), 71_200)
    save(session, new_reading(vehicle, reading_date=date(2026, 12, 19), mileage=84_800))

    assert get_items(user_client, vehicle)["Brake pads"] == {
        "id": item.id,
        "name": "Brake pads",
        "kind": "regular",
        "interval_km": 30_000,
        "interval_months": None,
        "expiry_date": None,
        "last_price": None,
        "status": "due_soon",
        "is_estimated": True,
        "last_done_on": "2024-11-24",
        "last_done_mileage": 55_500,
        "due_date": None,
        "due_mileage": 85_500,
        "days_left": None,
        "km_left": 500,
    }


def test_only_the_items_of_a_service_were_done(user_client, session, vehicle, today):
    done = save(session, new_item(vehicle, name="Done"))
    save(session, new_item(vehicle, name="Not done"))
    save(session, new_item(vehicle, name="Insurance", kind="expiry"))
    add_service(session, vehicle, TODAY, 80_000, done)

    items = get_items(user_client, vehicle)

    assert {name: item["status"] for name, item in items.items()} == {
        "Done": "none",
        "Not done": "unknown",
        "Insurance": "unknown",
    }


def test_an_older_service_does_not_replace_a_newer_one(
    user_client, session, vehicle, today
):
    item = save(session, new_item(vehicle, interval_km=10_000))
    add_service(session, vehicle, date(2026, 11, 1), 80_000, item)
    add_service(session, vehicle, date(2025, 11, 1), 60_000, item)
    # This newer service is without the item.
    add_service(session, vehicle, date(2026, 12, 1), 81_000)

    result = get_items(user_client, vehicle)["Brake fluid"]

    assert (result["last_done_on"], result["due_mileage"]) == ("2026-11-01", 90_000)


@pytest.mark.parametrize("mileages", [(80_000, 80_040), (80_040, 80_000)])
def test_of_two_services_on_one_day_the_higher_mileage_counts(
    user_client, session, vehicle, today, mileages
):
    item = save(session, new_item(vehicle, interval_km=10_000))
    for mileage in mileages:
        add_service(session, vehicle, date(2026, 11, 1), mileage, item)

    result = get_items(user_client, vehicle)["Brake fluid"]

    assert (result["last_done_mileage"], result["due_mileage"]) == (80_040, 90_040)


def test_an_interval_starts_at_the_mileage_of_the_service(
    user_client, session, vehicle, today
):
    item = save(session, new_item(vehicle, interval_km=10_000))
    add_service(session, vehicle, date(2026, 12, 1), 80_000, item)
    # A higher entry on the same day only counts for today's mileage.
    save(session, new_reading(vehicle, reading_date=date(2026, 12, 1), mileage=80_100))

    result = get_items(user_client, vehicle)["Brake fluid"]

    assert (result["due_mileage"], result["km_left"]) == (90_000, 9_900)


def test_changing_an_interval_or_an_expiry_date_changes_the_status(
    user_client, session, vehicle, today
):
    pads = save(session, new_item(vehicle, name="Pads"))
    toll = save(session, new_item(vehicle, name="Toll", kind="expiry"))
    add_service(session, vehicle, TODAY - timedelta(days=100), 80_000, pads)

    def change(item, **changes):
        values = {"name": item.name, "kind": item.kind} | changes
        url = f"/api/vehicles/{vehicle.id}/items/{item.id}"
        return user_client.put(url, json=values).json()["status"]

    assert change(pads) == "none"
    assert change(pads, interval_months=12) == "ok"
    assert change(pads, interval_months=4) == "due_soon"
    assert change(pads, interval_months=3) == "overdue"
    # The last entry is too old for an interval in kilometers.
    assert change(pads, interval_km=10_000) == "unknown"
    assert change(toll) == "unknown"
    assert change(toll, expiry_date="2027-12-31") == "ok"


def test_an_item_that_comes_back_has_its_old_services(
    user_client, session, vehicle, today
):
    item = save(session, new_item(vehicle, name="Brake pads"))
    add_service(session, vehicle, date(2026, 12, 1), 80_000, item)
    url = f"/api/vehicles/{vehicle.id}/items"
    user_client.delete(f"{url}/{item.id}")
    assert get_items(user_client, vehicle) == {}

    values = {"name": "Brake pads", "kind": "regular", "interval_km": 30_000}
    result = user_client.post(url, json=values).json()

    assert (result["status"], result["last_done_on"]) == ("ok", "2026-12-01")
    assert (result["due_mileage"], result["km_left"]) == (110_000, 30_000)
