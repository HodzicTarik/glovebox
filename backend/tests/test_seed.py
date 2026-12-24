import runpy
from datetime import date
from decimal import Decimal

import pytest
from helpers import ids, new_item, save
from sqlalchemy import func, select

from app.models import (
    Base,
    MaintenanceItem,
    Manual,
    OdometerReading,
    SentReminder,
    Service,
    ServiceItem,
    User,
    Vehicle,
)
from app import seed as seed_script
from app.seed import DEMO_EMAIL, seed

# The last day of a long month, because going back to a shorter one is special.
TODAY = date(2026, 3, 31)

PASSWORD = "demo password"


def get_car(session, model: str) -> Vehicle:
    return session.scalars(select(Vehicle).where(Vehicle.model == model)).one()


def get_entries(session, car: Vehicle) -> list[tuple[date, int]]:
    """Return the date and mileage of all services and readings, oldest first."""
    services = select(Service.service_date, Service.mileage).where(
        Service.vehicle_id == car.id
    )
    readings = select(OdometerReading.reading_date, OdometerReading.mileage).where(
        OdometerReading.vehicle_id == car.id
    )
    rows = [*session.execute(services), *session.execute(readings)]
    return sorted(tuple(row) for row in rows)


def get_done_items(session, car: Vehicle) -> dict[date, set[str]]:
    """Return the names of the items that were done, for each service date."""
    rows = session.execute(
        select(Service.service_date, MaintenanceItem.name)
        .join(ServiceItem, ServiceItem.service_id == Service.id)
        .join(MaintenanceItem, MaintenanceItem.id == ServiceItem.maintenance_item_id)
        .where(Service.vehicle_id == car.id)
    )
    done = {}
    for service_date, name in rows:
        done.setdefault(service_date, set()).add(name)
    return done


def get_items(session, car: Vehicle) -> dict[str, tuple]:
    """Return kind, intervals, expiry date and price of all items that are shown."""
    items = session.scalars(
        select(MaintenanceItem)
        .where(MaintenanceItem.vehicle_id == car.id)
        .where(MaintenanceItem.deleted_at.is_(None))
    )
    return {
        item.name: (
            item.kind,
            item.interval_km,
            item.interval_months,
            item.expiry_date,
            item.last_price,
        )
        for item in items
    }


def row_counts(session) -> dict[str, int]:
    return {
        name: session.scalar(select(func.count()).select_from(table))
        for name, table in Base.metadata.tables.items()
    }


def test_the_golf_has_the_data_from_the_spec(session):
    seed(session, TODAY, PASSWORD)
    golf = get_car(session, "Golf")

    assert (golf.make, golf.year, golf.fuel_type) == ("Volkswagen", 2018, "diesel")
    assert get_items(session, golf) == {
        "Engine oil and filter": ("regular", 15_000, 12, None, None),
        "Air filter": ("regular", None, None, None, None),
        "Cabin filter": ("regular", None, 12, None, None),
        "Timing belt and water pump": ("regular", 150_000, None, None, None),
        "Brake fluid": ("regular", None, 24, None, None),
        "Brake pads": ("regular", 30_000, None, None, None),
        "Tires": ("regular", None, None, None, None),
        "Registration": ("expiry", None, None, date(2026, 4, 20), Decimal("62.50")),
        "Insurance": ("expiry", None, None, date(2026, 10, 17), Decimal("640.00")),
        "Motorway vignette": (
            "expiry",
            None,
            None,
            date(2026, 3, 21),
            Decimal("103.80"),
        ),
    }
    assert get_entries(session, golf) == [
        (date(2024, 2, 29), 55_500),
        (date(2025, 1, 31), 68_000),
        (date(2025, 4, 20), 71_200),
        (date(2025, 12, 31), 81_400),
        (date(2026, 1, 25), 82_400),
        (date(2026, 2, 24), 83_600),
        (date(2026, 3, 26), 84_800),
    ]
    assert get_done_items(session, golf) == {
        date(2024, 2, 29): {"Brake fluid", "Brake pads"},
        date(2025, 1, 31): {"Air filter"},
        date(2025, 4, 20): {"Cabin filter"},
        date(2025, 12, 31): {"Engine oil and filter", "Wiper blades"},
    }


def test_the_yaris_has_the_data_from_the_spec(session):
    seed(session, TODAY, PASSWORD)
    yaris = get_car(session, "Yaris")

    assert (yaris.make, yaris.year, yaris.fuel_type) == ("Toyota", 2015, "petrol")
    assert get_items(session, yaris) == {
        "Engine oil and filter": ("regular", 15_000, None, None, None),
        "Air filter": ("regular", None, None, None, None),
        "Cabin filter": ("regular", 15_000, 12, None, None),
        "Timing belt and water pump": ("regular", None, None, None, None),
        "Brake fluid": ("regular", None, 24, None, None),
        "Brake pads": ("regular", 30_000, None, None, None),
        "Tires": ("regular", None, None, None, None),
        "Registration": ("expiry", None, None, None, None),
        "Insurance": ("expiry", None, None, date(2026, 7, 29), None),
    }
    assert get_entries(session, yaris) == [
        (date(2023, 3, 31), 91_500),
        (date(2025, 10, 22), 118_000),
        (date(2025, 11, 21), 119_000),
        (date(2025, 12, 21), 120_000),
        (date(2026, 1, 20), 121_000),
    ]
    assert get_done_items(session, yaris) == {
        date(2023, 3, 31): {"Brake pads"},
        date(2025, 10, 22): {"Engine oil and filter", "Cabin filter", "Brake fluid"},
    }


def test_some_services_have_a_price_and_a_note_and_some_have_neither(session):
    seed(session, TODAY, PASSWORD)

    services = session.scalars(select(Service)).all()
    assert any(service.price and service.note for service in services)
    assert any(service.price is None and service.note is None for service in services)


@pytest.mark.parametrize(
    "today", [TODAY, date(2028, 2, 29), date(2026, 12, 23), date(2027, 1, 1)]
)
def test_the_entries_follow_the_mileage_rules_on_any_day(session, today):
    seed(session, today, PASSWORD)

    for model in ("Golf", "Yaris"):
        entries = get_entries(session, get_car(session, model))
        mileages = [mileage for _, mileage in entries]
        assert mileages == sorted(mileages)
        assert entries[-1][0] < today


def test_reminders_and_manuals_stay_empty(session):
    seed(session, TODAY, PASSWORD)

    assert ids(session, SentReminder) == set()
    assert ids(session, Manual) == set()
    assert session.scalars(select(Vehicle.mileage_requested_on)).all() == [None, None]


def test_running_the_seed_twice_leaves_no_duplicates(session):
    seed(session, TODAY, PASSWORD)
    counts = row_counts(session)

    seed(session, TODAY, PASSWORD)

    assert row_counts(session) == counts
    assert session.scalars(select(User.email)).all() == [DEMO_EMAIL]
    assert len(ids(session, Vehicle)) == 2


def test_the_seed_keeps_other_users(session, user, vehicle):
    item = save(session, new_item(vehicle))

    seed(session, TODAY, PASSWORD)
    seed(session, TODAY, PASSWORD)

    assert user.id in ids(session, User)
    assert vehicle.id in ids(session, Vehicle)
    assert item.id in ids(session, MaintenanceItem)


def test_the_script_uses_the_date_in_sarajevo(client, session, monkeypatch):
    # The fixture client makes the script save on the connection of the test.
    monkeypatch.setattr("app.dates.today", lambda: TODAY)
    monkeypatch.setattr("app.config.settings.demo_password", PASSWORD)

    runpy.run_path(seed_script.__file__, run_name="__main__")

    golf = get_car(session, "Golf")
    assert get_items(session, golf)["Registration"][3] == date(2026, 4, 20)


def test_the_demo_user_can_log_in(client, session):
    seed(session, TODAY, PASSWORD)

    response = client.post(
        "/api/auth/login", json={"email": DEMO_EMAIL, "password": PASSWORD}
    )

    assert response.status_code == 200


@pytest.mark.parametrize("password", ["", "secret7", "secret7" * 20])
def test_a_missing_or_invalid_password_stops_the_seed(session, password):
    seed(session, TODAY, PASSWORD)
    counts = row_counts(session)
    demo_user = session.execute(select(User.id, User.password_hash)).one()

    with pytest.raises(SystemExit) as error:
        seed(session, TODAY, password)

    assert "DEMO_PASSWORD" in str(error.value)
    assert "secret7" not in str(error.value)
    assert row_counts(session) == counts
    assert session.execute(select(User.id, User.password_hash)).one() == demo_user
