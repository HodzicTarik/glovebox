from datetime import date

from fastapi.routing import iter_route_contexts
from sqlalchemy import select

from app.auth import create_token
from app.main import app
from app.models import (
    Base,
    MaintenanceItem,
    OdometerReading,
    Service,
    User,
    Vehicle,
)

DAY = date(2026, 1, 15)

# An id that no row has.
MISSING_ID = 2_000_000_000


def new_user(**changes) -> User:
    values = {"email": "other@example.com", "password_hash": "not a real hash"}
    return User(**values | changes)


def new_vehicle(user: User, **changes) -> Vehicle:
    values = {
        "user_id": user.id,
        "make": "Toyota",
        "model": "Yaris",
        "year": 2015,
        "fuel_type": "petrol",
        "license_plate": "W-67890B",
    }
    return Vehicle(**values | changes)


def new_reading(vehicle: Vehicle, **changes) -> OdometerReading:
    values = {"vehicle_id": vehicle.id, "reading_date": DAY, "mileage": 50_000}
    return OdometerReading(**values | changes)


def new_item(vehicle: Vehicle, **changes) -> MaintenanceItem:
    values = {"vehicle_id": vehicle.id, "name": "Brake fluid", "kind": "regular"}
    return MaintenanceItem(**values | changes)


def new_service(vehicle: Vehicle, **changes) -> Service:
    values = {"vehicle_id": vehicle.id, "service_date": DAY, "mileage": 50_000}
    return Service(**values | changes)


def login_header(user: User) -> dict[str, str]:
    return {"Authorization": f"Bearer {create_token(user.id)}"}


def get_all_routes() -> set[tuple[str, str]]:
    """Return the method and path of every route, also of those not in the docs."""
    return {
        (method, route.path)
        for route in iter_route_contexts(app.routes)
        # A mounted app has no methods.
        for method in route.methods or {"GET"}
        if method != "HEAD"
    }


def save(session, row):
    session.add(row)
    session.flush()
    return row


def ids(session, model) -> set[int]:
    return set(session.scalars(select(model.id)))


def all_rows(session) -> dict[str, list]:
    """Return the content of every table, to see if something changed."""
    return {
        name: sorted(session.execute(select(table)).all(), key=str)
        for name, table in Base.metadata.tables.items()
    }
