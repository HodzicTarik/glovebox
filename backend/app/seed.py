"""Create a demo user with two cars: python -m app.seed

This is only for development. The demo user gets the password DEMO_PASSWORD from
backend/.env. Running it again deletes the demo user with everything they own and
creates it again. Other users are not touched.

specs/2026-12-23-database-schema/requirements.md lists the status that every item
has to show. All dates are calculated from today, so this is right on any day.
"""

from calendar import monthrange
from datetime import UTC, date, datetime, time, timedelta
from decimal import Decimal

from pydantic import TypeAdapter, ValidationError
from sqlalchemy import delete
from sqlalchemy.orm import Session

from app.auth import hash_password
from app.config import settings
from app.database import SessionLocal
from app.default_items import DEFAULT_ITEMS
from app.models import (
    MaintenanceItem,
    OdometerReading,
    Service,
    ServiceItem,
    User,
    Vehicle,
)
from app.schemas import NewPassword

DEMO_EMAIL = "demo@example.com"


def months_before(day: date, months: int) -> date:
    """Go back whole months. A day like the 31st moves to the month's last day."""
    year, month = divmod(day.year * 12 + day.month - 1 - months, 12)
    last_day = monthrange(year, month + 1)[1]
    return date(year, month + 1, min(day.day, last_day))


def add_car(
    session: Session,
    vehicle: Vehicle,
    items: dict[str, dict],
    services: list[tuple[Service, list[str]]],
    readings: list[tuple[date, int]],
) -> None:
    """Save a vehicle with the default items and everything that belongs to it.

    items contains the values that differ from the default items, and items of
    the owner. Each service comes with the names of the items that were done.
    """
    session.add(vehicle)
    session.flush()

    values = {name: {"kind": kind} for name, kind in DEFAULT_ITEMS}
    for name, changes in items.items():
        values[name] = values.get(name, {}) | changes
    saved_items = {
        name: MaintenanceItem(vehicle_id=vehicle.id, name=name, **fields)
        for name, fields in values.items()
    }
    session.add_all(saved_items.values())

    for service, _ in services:
        service.vehicle_id = vehicle.id
        session.add(service)
    session.flush()

    for service, done in services:
        for name in done:
            session.add(
                ServiceItem(
                    service_id=service.id, maintenance_item_id=saved_items[name].id
                )
            )
    for reading_date, mileage in readings:
        session.add(
            OdometerReading(
                vehicle_id=vehicle.id, reading_date=reading_date, mileage=mileage
            )
        )
    session.flush()


def add_golf(session: Session, user: User, today: date) -> None:
    """Add a car with regular entries. It has an example for every status."""
    add_car(
        session,
        Vehicle(
            user_id=user.id,
            make="Volkswagen",
            model="Golf",
            year=2018,
            fuel_type="diesel",
            license_plate="W-12345A",
        ),
        items={
            "Engine oil and filter": {"interval_km": 15_000, "interval_months": 12},
            "Cabin filter": {"interval_months": 12},
            "Timing belt and water pump": {"interval_km": 150_000},
            "Brake fluid": {"interval_months": 24},
            "Brake pads": {"interval_km": 30_000},
            "Registration": {
                "expiry_date": today + timedelta(days=20),
                "last_price": Decimal("62.50"),
            },
            "Insurance": {
                "expiry_date": today + timedelta(days=200),
                "last_price": Decimal("640.00"),
            },
            "Motorway vignette": {
                "kind": "expiry",
                "expiry_date": today - timedelta(days=10),
                "last_price": Decimal("103.80"),
            },
            "Wiper blades": {
                "kind": "regular",
                "deleted_at": datetime.combine(
                    today - timedelta(days=30), time(12), tzinfo=UTC
                ),
            },
        },
        services=[
            (
                Service(
                    service_date=months_before(today, 25),
                    mileage=55_500,
                    price=Decimal("310.00"),
                    note="Brake pads front and rear",
                ),
                ["Brake fluid", "Brake pads"],
            ),
            (
                Service(service_date=months_before(today, 14), mileage=68_000),
                ["Air filter"],
            ),
            (
                Service(
                    service_date=months_before(today, 12) + timedelta(days=20),
                    mileage=71_200,
                    price=Decimal("39.90"),
                ),
                ["Cabin filter"],
            ),
            (
                Service(
                    service_date=months_before(today, 3),
                    mileage=81_400,
                    price=Decimal("189.90"),
                    note="Oil 5W-30, new wiper blades",
                ),
                ["Engine oil and filter", "Wiper blades"],
            ),
        ],
        readings=[
            (today - timedelta(days=65), 82_400),
            (today - timedelta(days=35), 83_600),
            (today - timedelta(days=5), 84_800),
        ],
    )


def add_yaris(session: Session, user: User, today: date) -> None:
    """Add a car whose last entry is too old to calculate its mileage."""
    add_car(
        session,
        Vehicle(
            user_id=user.id,
            make="Toyota",
            model="Yaris",
            year=2015,
            fuel_type="petrol",
            license_plate="W-67890B",
        ),
        items={
            "Engine oil and filter": {"interval_km": 15_000},
            "Cabin filter": {"interval_km": 15_000, "interval_months": 12},
            "Brake fluid": {"interval_months": 24},
            "Brake pads": {"interval_km": 30_000},
            "Insurance": {"expiry_date": today + timedelta(days=120)},
        },
        services=[
            (
                Service(service_date=months_before(today, 36), mileage=91_500),
                ["Brake pads"],
            ),
            (
                Service(
                    service_date=today - timedelta(days=160),
                    mileage=118_000,
                    price=Decimal("245.00"),
                ),
                ["Engine oil and filter", "Cabin filter", "Brake fluid"],
            ),
        ],
        readings=[
            (today - timedelta(days=130), 119_000),
            (today - timedelta(days=100), 120_000),
            (today - timedelta(days=70), 121_000),
        ],
    )


def seed(session: Session, today: date, password: str) -> None:
    try:
        # The same rules as for registering.
        TypeAdapter(NewPassword).validate_python(password)
    except ValidationError:
        # The original error contains the password, so it isn't shown.
        raise SystemExit(
            "DEMO_PASSWORD is missing or has the wrong length. Set it in "
            "backend/.env, with 8 to 128 characters. Nothing was changed."
        ) from None

    session.execute(delete(User).where(User.email == DEMO_EMAIL))

    user = User(email=DEMO_EMAIL, password_hash=hash_password(password))
    session.add(user)
    session.flush()
    add_golf(session, user, today)
    add_yaris(session, user, today)


if __name__ == "__main__":
    with SessionLocal.begin() as new_session:
        seed(new_session, date.today(), settings.demo_password)
    print(f"Created the demo user {DEMO_EMAIL} with two cars.")
