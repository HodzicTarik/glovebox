from datetime import date

import pytest
from sqlalchemy import delete, select

from app.models import FUEL_TYPES, OdometerReading, User, Vehicle

DAY = date(2026, 1, 15)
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


def save(session, row):
    session.add(row)
    session.flush()
    return row


def ids(session, model) -> set[int]:
    return set(session.scalars(select(model.id)))


# users


def test_an_email_can_be_used_only_once(user, assert_refused):
    assert_refused(new_user(email=user.email), "uq_users_email")


def test_an_email_must_be_lowercase(assert_refused):
    assert_refused(new_user(email="Other@example.com"), "ck_users_email_lowercase")


@pytest.mark.parametrize("column", ["email", "password_hash"])
def test_required_user_columns(assert_refused, column):
    assert_refused(new_user(**{column: None}), column)


# vehicles


@pytest.mark.parametrize("year", [1899, 2101])
def test_a_year_outside_the_range_is_refused(user, assert_refused, year):
    assert_refused(new_vehicle(user, year=year), "ck_vehicles_year_range")


@pytest.mark.parametrize("year", [1900, 2100])
def test_the_first_and_last_year_are_accepted(session, user, year):
    save(session, new_vehicle(user, year=year))


@pytest.mark.parametrize("fuel_type", ["steam", "Diesel", ""])
def test_an_unknown_fuel_type_is_refused(user, assert_refused, fuel_type):
    assert_refused(
        new_vehicle(user, fuel_type=fuel_type), "ck_vehicles_fuel_type_known"
    )


@pytest.mark.parametrize("fuel_type", FUEL_TYPES)
def test_every_fuel_type_is_accepted(session, user, fuel_type):
    save(session, new_vehicle(user, fuel_type=fuel_type))


@pytest.mark.parametrize(
    "column", ["user_id", "make", "model", "year", "fuel_type", "license_plate"]
)
def test_required_vehicle_columns(user, assert_refused, column):
    assert_refused(new_vehicle(user, **{column: None}), column)


def test_a_vehicle_needs_an_existing_user(user, assert_refused):
    assert_refused(new_vehicle(user, user_id=MISSING_ID), "fk_vehicles_user_id_users")


def test_the_date_of_the_monthly_email_is_optional(session, vehicle):
    assert vehicle.mileage_requested_on is None

    vehicle.mileage_requested_on = DAY
    session.flush()
    session.refresh(vehicle)
    assert vehicle.mileage_requested_on == DAY


# odometer_readings


def test_a_vehicle_has_one_reading_per_date(session, vehicle, assert_refused):
    save(session, new_reading(vehicle))

    assert_refused(
        new_reading(vehicle, mileage=50_100),
        "uq_odometer_readings_vehicle_id_reading_date",
    )


def test_two_vehicles_can_have_readings_on_the_same_date(session, user, vehicle):
    other_vehicle = save(session, new_vehicle(user))

    save(session, new_reading(vehicle))
    save(session, new_reading(other_vehicle))


def test_a_mileage_cannot_be_negative(vehicle, assert_refused):
    assert_refused(
        new_reading(vehicle, mileage=-1), "ck_odometer_readings_mileage_not_negative"
    )


def test_a_mileage_can_be_zero(session, vehicle):
    save(session, new_reading(vehicle, mileage=0))


@pytest.mark.parametrize("column", ["vehicle_id", "reading_date", "mileage"])
def test_required_reading_columns(vehicle, assert_refused, column):
    assert_refused(new_reading(vehicle, **{column: None}), column)


def test_a_reading_needs_an_existing_vehicle(vehicle, assert_refused):
    assert_refused(
        new_reading(vehicle, vehicle_id=MISSING_ID),
        "fk_odometer_readings_vehicle_id_vehicles",
    )


# Deletions


def test_deleting_a_user_removes_only_what_they_own(session, user, vehicle):
    save(session, new_reading(vehicle))
    other_user = save(session, new_user())
    other_vehicle = save(session, new_vehicle(other_user))
    other_reading = save(session, new_reading(other_vehicle))

    session.execute(delete(User).where(User.id == user.id))

    assert ids(session, User) == {other_user.id}
    assert ids(session, Vehicle) == {other_vehicle.id}
    assert ids(session, OdometerReading) == {other_reading.id}


def test_deleting_a_vehicle_removes_only_its_readings(session, user, vehicle):
    save(session, new_reading(vehicle))
    other_vehicle = save(session, new_vehicle(user))
    other_reading = save(session, new_reading(other_vehicle))

    session.execute(delete(Vehicle).where(Vehicle.id == vehicle.id))

    assert ids(session, User) == {user.id}
    assert ids(session, Vehicle) == {other_vehicle.id}
    assert ids(session, OdometerReading) == {other_reading.id}


def test_deleting_a_reading_removes_nothing_else(session, vehicle):
    reading = save(session, new_reading(vehicle))
    other_reading = save(session, new_reading(vehicle, reading_date=date(2026, 2, 15)))

    session.execute(delete(OdometerReading).where(OdometerReading.id == reading.id))

    assert ids(session, Vehicle) == {vehicle.id}
    assert ids(session, OdometerReading) == {other_reading.id}
