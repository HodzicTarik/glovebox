from datetime import date, timedelta

import pytest
from fastapi import HTTPException
from helpers import ids, new_reading, new_service, new_vehicle, save
from sqlalchemy import delete as delete_rows
from sqlalchemy import select

from app.mileage import Entry, check_mileage_fits
from app.models import OdometerReading, Service, Vehicle

# Today is 24 December 2026 in all tests of this file.
pytestmark = pytest.mark.usefixtures("today")

SEPTEMBER = date(2026, 9, 1)
OCTOBER = date(2026, 10, 1)
NOVEMBER = date(2026, 11, 1)
DECEMBER = date(2026, 12, 1)
TODAY = date(2026, 12, 24)


def reading(vehicle, day: date, mileage: int) -> OdometerReading:
    return new_reading(vehicle, reading_date=day, mileage=mileage)


def service(vehicle, day: date, mileage: int) -> Service:
    return new_service(vehicle, service_date=day, mileage=mileage)


def enter(client, vehicle, day: date | str, mileage: int):
    values = {"date": str(day), "mileage": mileage}
    return client.post(f"/api/vehicles/{vehicle.id}/mileage", json=values)


def get_list(client, vehicle) -> list[tuple[str, int]]:
    response = client.get(f"/api/vehicles/{vehicle.id}/mileage")
    assert response.status_code == 200
    return [(entry["date"], entry["mileage"]) for entry in response.json()]


def assert_saved(response, day: date, mileage: int) -> None:
    assert response.status_code == 201
    assert response.json() == {
        "id": response.json()["id"],
        "date": str(day),
        "mileage": mileage,
    }


def assert_does_not_fit(response, allowed: str) -> None:
    assert response.status_code == 409
    assert response.json() == {"detail": f"The mileage has to be {allowed}"}


def assert_invalid(response, field: str) -> None:
    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]


@pytest.fixture(
    params=[(reading, reading), (service, service), (reading, service)]
    + [(service, reading)],
    ids=["entries", "services", "entry and service", "service and entry"],
)
def two_entries(request, session, vehicle) -> None:
    """82,000 km on 1 October and 84,000 km on 1 December."""
    first, second = request.param
    save(session, first(vehicle, OCTOBER, 82_000))
    save(session, second(vehicle, DECEMBER, 84_000))


# The mileage has to fit


@pytest.mark.parametrize("mileage", [82_000, 83_000, 84_000])
def test_a_mileage_between_two_entries_is_saved(
    user_client, vehicle, two_entries, mileage
):
    assert_saved(enter(user_client, vehicle, NOVEMBER, mileage), NOVEMBER, mileage)
    assert ("2026-11-01", mileage) in get_list(user_client, vehicle)


@pytest.mark.parametrize(
    ("day", "mileage", "allowed"),
    [
        (
            NOVEMBER,
            84_001,
            "between 82,000 km (2026-10-01) and 84,000 km (2026-12-01)",
        ),
        (
            NOVEMBER,
            81_999,
            "between 82,000 km (2026-10-01) and 84,000 km (2026-12-01)",
        ),
        (date(2026, 12, 20), 83_900, "at least 84,000 km (2026-12-01)"),
        (SEPTEMBER, 82_500, "at most 82,000 km (2026-10-01)"),
    ],
)
def test_a_mileage_that_does_not_fit_is_refused(
    user_client, vehicle, two_entries, day, mileage, allowed
):
    before = get_list(user_client, vehicle)

    assert_does_not_fit(enter(user_client, vehicle, day, mileage), allowed)
    assert get_list(user_client, vehicle) == before


def test_the_message_names_the_closest_entries(user_client, session, vehicle):
    for day, mileage in [
        (SEPTEMBER, 82_000),
        (OCTOBER, 82_000),
        (DECEMBER, 84_000),
        (date(2026, 12, 10), 84_000),
    ]:
        save(session, reading(vehicle, day, mileage))

    assert_does_not_fit(
        enter(user_client, vehicle, NOVEMBER, 90_000),
        "between 82,000 km (2026-10-01) and 84,000 km (2026-12-01)",
    )


def test_the_first_entry_can_have_any_mileage(user_client, vehicle):
    assert_saved(enter(user_client, vehicle, NOVEMBER, 0), NOVEMBER, 0)


def test_entries_of_another_vehicle_do_not_count(user_client, session, user, vehicle):
    other_vehicle = save(session, new_vehicle(user))
    save(session, service(other_vehicle, SEPTEMBER, 190_000))
    save(session, reading(other_vehicle, OCTOBER, 200_000))

    assert_saved(enter(user_client, vehicle, NOVEMBER, 83_000), NOVEMBER, 83_000)


def test_a_vehicle_that_was_just_deleted_is_not_found(session, vehicle):
    # Another request deleted it after this one had found it.
    session.execute(
        delete_rows(Vehicle).where(Vehicle.id == vehicle.id),
        execution_options={"synchronize_session": False},
    )

    with pytest.raises(HTTPException) as error:
        check_mileage_fits(session, vehicle, Entry(83_000, NOVEMBER))

    assert (error.value.status_code, error.value.detail) == (404, "Vehicle not found")


# Several entries on one date


def test_a_second_entry_replaces_the_one_of_the_same_date(
    user_client, vehicle, session
):
    first = enter(user_client, vehicle, NOVEMBER, 83_000)
    second = enter(user_client, vehicle, NOVEMBER, 82_500)

    assert_saved(first, NOVEMBER, 83_000)
    assert_saved(second, NOVEMBER, 82_500)
    assert get_list(user_client, vehicle) == [("2026-11-01", 82_500)]
    assert ids(session, OdometerReading) == {second.json()["id"]}


@pytest.mark.parametrize("wrong", [90_000, 100])
def test_a_wrong_entry_can_be_replaced_although_it_does_not_fit(
    user_client, session, vehicle, two_entries, wrong
):
    save(session, reading(vehicle, NOVEMBER, wrong))

    assert_saved(enter(user_client, vehicle, NOVEMBER, 83_000), NOVEMBER, 83_000)


def test_an_entry_that_does_not_fit_replaces_nothing(user_client, vehicle, two_entries):
    enter(user_client, vehicle, NOVEMBER, 83_000)

    assert enter(user_client, vehicle, NOVEMBER, 85_000).status_code == 409
    assert ("2026-11-01", 83_000) in get_list(user_client, vehicle)


@pytest.mark.parametrize("mileage", [83_500, 84_500])
def test_a_service_of_the_same_date_can_have_another_mileage(
    user_client, session, vehicle, mileage
):
    save(session, reading(vehicle, OCTOBER, 82_000))
    saved_service = save(session, service(vehicle, DECEMBER, 84_000))

    assert_saved(enter(user_client, vehicle, DECEMBER, mileage), DECEMBER, mileage)
    session.refresh(saved_service)
    assert saved_service.mileage == 84_000


def test_a_day_with_two_entries_limits_other_days_in_both_directions(
    user_client, session, vehicle
):
    save(session, reading(vehicle, NOVEMBER, 50_000))
    save(session, service(vehicle, NOVEMBER, 50_040))

    # Later dates start at the higher one, and earlier dates end at the lower one.
    assert_does_not_fit(
        enter(user_client, vehicle, DECEMBER, 50_039), "at least 50,040 km (2026-11-01)"
    )
    assert_does_not_fit(
        enter(user_client, vehicle, OCTOBER, 50_001), "at most 50,000 km (2026-11-01)"
    )
    assert_saved(enter(user_client, vehicle, DECEMBER, 50_040), DECEMBER, 50_040)
    assert_saved(enter(user_client, vehicle, OCTOBER, 50_000), OCTOBER, 50_000)


# Input


def test_an_entry_from_today_is_saved(user_client, vehicle):
    assert_saved(enter(user_client, vehicle, TODAY, 84_800), TODAY, 84_800)


@pytest.mark.parametrize("days", [1, 365])
def test_a_date_in_the_future_is_refused(user_client, session, vehicle, days):
    day = TODAY + timedelta(days=days)

    assert_invalid(enter(user_client, vehicle, day, 84_800), "date")
    assert ids(session, OdometerReading) == set()


@pytest.mark.parametrize("mileage", [0, 9_999_999])
def test_the_lowest_and_highest_mileage(user_client, vehicle, mileage):
    assert_saved(enter(user_client, vehicle, NOVEMBER, mileage), NOVEMBER, mileage)


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("mileage", -1),
        ("mileage", 10_000_000),
        ("mileage", 83_000.5),
        ("mileage", None),
        ("date", "2026-02-30"),
        ("date", "24.12.2026"),
        ("date", ""),
        ("date", None),
    ],
)
def test_invalid_input_is_refused(user_client, session, vehicle, field, value):
    values = {"date": "2026-11-01", "mileage": 83_000} | {field: value}

    response = user_client.post(f"/api/vehicles/{vehicle.id}/mileage", json=values)

    assert_invalid(response, field)
    assert ids(session, OdometerReading) == set()


@pytest.mark.parametrize("field", ["date", "mileage"])
def test_both_fields_are_required(user_client, vehicle, field):
    values = {"date": "2026-11-01", "mileage": 83_000}
    del values[field]

    response = user_client.post(f"/api/vehicles/{vehicle.id}/mileage", json=values)

    assert_invalid(response, field)


# List


def test_the_list_is_empty_without_entries(user_client, vehicle):
    assert get_list(user_client, vehicle) == []


def test_the_list_has_only_the_entries_of_this_vehicle_newest_first(
    user_client, session, user, vehicle
):
    other_vehicle = save(session, new_vehicle(user))
    save(session, reading(other_vehicle, NOVEMBER, 1_000))
    save(session, service(vehicle, SEPTEMBER, 81_000))
    for day, mileage in [(OCTOBER, 82_000), (DECEMBER, 84_000), (NOVEMBER, 83_000)]:
        assert_saved(enter(user_client, vehicle, day, mileage), day, mileage)

    assert get_list(user_client, vehicle) == [
        ("2026-12-01", 84_000),
        ("2026-11-01", 83_000),
        ("2026-10-01", 82_000),
    ]


# Delete


def delete(client, vehicle, entry_id: int):
    return client.delete(f"/api/vehicles/{vehicle.id}/mileage/{entry_id}")


def test_deleting_an_entry_deletes_only_this_one(user_client, session, vehicle):
    entry = save(session, reading(vehicle, OCTOBER, 82_000))
    save(session, reading(vehicle, NOVEMBER, 83_000))

    response = delete(user_client, vehicle, entry.id)

    assert response.status_code == 204
    assert response.content == b""
    assert get_list(user_client, vehicle) == [("2026-11-01", 83_000)]
    assert delete(user_client, vehicle, entry.id).status_code == 404


def test_after_deleting_a_wrong_entry_the_right_one_fits(user_client, vehicle):
    wrong = enter(user_client, vehicle, OCTOBER, 820_000).json()
    refused = enter(user_client, vehicle, NOVEMBER, 83_000)
    assert_does_not_fit(refused, "at least 820,000 km (2026-10-01)")

    delete(user_client, vehicle, wrong["id"])

    assert_saved(enter(user_client, vehicle, NOVEMBER, 83_000), NOVEMBER, 83_000)


def test_the_mileage_of_a_service_cannot_be_deleted_here(user_client, session, vehicle):
    saved_service = save(session, service(vehicle, OCTOBER, 82_000))

    response = delete(user_client, vehicle, saved_service.id)

    assert response.status_code == 404
    assert response.json() == {"detail": "Mileage entry not found"}
    assert ids(session, Service) == {saved_service.id}


def test_an_entry_of_another_vehicle_cannot_be_deleted(
    user_client, session, user, vehicle
):
    other_vehicle = save(session, new_vehicle(user))
    entry = save(session, reading(other_vehicle, OCTOBER, 82_000))

    response = delete(user_client, vehicle, entry.id)

    assert response.status_code == 404
    assert response.json() == {"detail": "Mileage entry not found"}
    assert session.scalars(select(OdometerReading.id)).all() == [entry.id]


@pytest.mark.parametrize("entry_id", ["abc", "0", "2147483648"])
def test_an_invalid_entry_id_gives_422(user_client, vehicle, entry_id):
    assert delete(user_client, vehicle, entry_id).status_code == 422
