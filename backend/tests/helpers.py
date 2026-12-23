from sqlalchemy import select

from app.models import User, Vehicle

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


def save(session, row):
    session.add(row)
    session.flush()
    return row


def ids(session, model) -> set[int]:
    return set(session.scalars(select(model.id)))
