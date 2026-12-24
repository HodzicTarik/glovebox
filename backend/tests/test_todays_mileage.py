from datetime import date

import pytest
from helpers import new_reading, new_service, new_vehicle, save

from app.mileage import Entry, VehicleMileage, calculate_mileage

# The day of all examples in the spec.
TODAY = date(2026, 12, 24)


def calculate(*entries: tuple[date, int], today: date = TODAY) -> VehicleMileage:
    return calculate_mileage([Entry(mileage, day) for day, mileage in entries], today)


# The rules, without the database


def test_no_entry():
    assert calculate() == VehicleMileage(
        last_entry=None, today=None, is_estimated=False
    )


@pytest.mark.parametrize(
    ("entries", "today", "is_estimated"),
    [
        # 13,520 km in 338 days are 40 km a day, and 10 days have passed.
        ([(date(2026, 1, 10), 70_000), (date(2026, 12, 14), 83_520)], 83_920, True),
        # The first entry is older than 12 months.
        (
            [
                (date(2025, 12, 20), 60_000),
                (date(2026, 1, 10), 70_000),
                (date(2026, 12, 14), 83_520),
            ],
            83_920,
            True,
        ),
        # 14 days apart, so 30 km a day, and 9 days have passed.
        ([(date(2026, 12, 1), 50_000), (date(2026, 12, 15), 50_420)], 50_690, True),
        # Only 13 days apart, so there is no average.
        ([(date(2026, 12, 1), 50_000), (date(2026, 12, 14), 50_390)], 50_390, False),
        # Only one entry
        ([(date(2026, 12, 14), 83_520)], 83_520, False),
        # The last entry is from today, so nothing has to be estimated.
        ([(date(2026, 1, 10), 70_000), (TODAY, 83_520)], 83_520, False),
        # The last entry is from yesterday.
        ([(date(2026, 12, 13), 1_000), (date(2026, 12, 23), 1_100)], 1_100, False),
        ([(date(2026, 12, 3), 1_000), (date(2026, 12, 23), 1_200)], 1_210, True),
    ],
)
def test_todays_mileage(entries, today, is_estimated):
    day, mileage = entries[-1]

    assert calculate(*entries) == ((mileage, day), today, is_estimated)


def test_60_days_without_an_entry_still_count():
    # 10 km a day
    entries = [(date(2026, 9, 25), 120_700), (date(2026, 10, 25), 121_000)]

    assert calculate(*entries) == ((121_000, date(2026, 10, 25)), 121_600, True)


def test_after_61_days_without_an_entry_nothing_is_calculated():
    entries = [(date(2026, 9, 24), 120_700), (date(2026, 10, 24), 121_000)]

    assert calculate(*entries) == ((121_000, date(2026, 10, 24)), None, False)


@pytest.mark.parametrize(
    ("last_day", "today"), [(date(2026, 10, 25), 121_000), (date(2026, 10, 24), None)]
)
def test_the_60_days_also_apply_without_an_average(last_day, today):
    assert calculate((last_day, 121_000)) == ((121_000, last_day), today, False)


def test_an_entry_from_exactly_one_year_ago_counts():
    # 3,550 km in 355 days are 10 km a day. The entry in between would lead to
    # another average.
    entries = [
        (date(2025, 12, 24), 10_000),
        (date(2026, 11, 14), 10_100),
        (date(2026, 12, 14), 13_550),
    ]

    assert calculate(*entries).today == 13_650


def test_an_entry_from_one_year_and_one_day_ago_does_not_count():
    # 300 km in 30 days are 10 km a day.
    entries = [
        (date(2025, 12, 23), 1_000),
        (date(2026, 11, 14), 13_250),
        (date(2026, 12, 14), 13_550),
    ]

    assert calculate(*entries).today == 13_650


def test_one_year_ago_on_a_leap_day():
    # One year before 29 February 2028 is 28 February 2027.
    entries = [(date(2027, 2, 28), 10_000), (date(2028, 2, 28), 13_650)]

    assert calculate(*entries, today=date(2028, 2, 29)).today == 13_660


def test_the_highest_entry_of_a_day_counts():
    # 300 km in 30 days are 10 km a day. The lower entries would change this.
    entries = [
        (date(2026, 11, 14), 50_000),
        (date(2026, 11, 14), 49_000),
        (date(2026, 12, 14), 50_100),
        (date(2026, 12, 14), 50_300),
    ]

    for each in (entries, entries[::-1]):
        result = calculate(*each)
        assert result == ((50_300, date(2026, 12, 14)), 50_400, True)


def test_two_entries_on_one_day_are_not_an_average():
    day = date(2026, 12, 14)

    assert calculate((day, 50_000), (day, 50_040)) == ((50_040, day), 50_040, False)


def test_a_car_that_stands_still():
    entries = [(date(2026, 11, 14), 50_000), (date(2026, 12, 14), 50_000)]

    assert calculate(*entries) == ((50_000, date(2026, 12, 14)), 50_000, True)


@pytest.mark.parametrize(("distance", "today"), [(100, 50_133), (200, 50_267)])
def test_the_estimate_is_rounded(distance, today):
    # 10 days after 30 days with this distance: a third is added.
    entries = [
        (date(2026, 11, 14), 50_000),
        (date(2026, 12, 14), 50_000 + distance),
    ]

    result = calculate(*entries).today
    assert isinstance(result, int)
    assert result == today


# The response of the API


def get_mileage(client, vehicle) -> dict:
    return client.get(f"/api/vehicles/{vehicle.id}").json()["mileage"]


def test_a_vehicle_shows_its_last_entry_and_todays_mileage(
    user_client, session, vehicle, today
):
    # The example in the spec, once with a mileage entry and once with a service
    # as the last entry.
    save(
        session,
        new_service(vehicle, service_date=date(2026, 1, 13), mileage=71_200),
    )
    save(session, new_reading(vehicle, reading_date=date(2026, 12, 19), mileage=84_800))
    expected = {
        "last_entry": {"date": "2026-12-19", "mileage": 84_800},
        "today": 85_000,
        "is_estimated": True,
    }
    assert get_mileage(user_client, vehicle) == expected

    save(
        session,
        new_service(vehicle, service_date=date(2026, 12, 20), mileage=84_840),
    )
    assert get_mileage(user_client, vehicle) == {
        "last_entry": {"date": "2026-12-20", "mileage": 84_840},
        "today": 85_000,
        "is_estimated": True,
    }


def test_the_mileage_is_calculated_again_for_every_response(
    user_client, vehicle, today
):
    url = f"/api/vehicles/{vehicle.id}/mileage"
    assert get_mileage(user_client, vehicle)["last_entry"] is None

    entry = user_client.post(url, json={"date": "2026-12-14", "mileage": 50_000})
    assert get_mileage(user_client, vehicle) == {
        "last_entry": {"date": "2026-12-14", "mileage": 50_000},
        "today": 50_000,
        "is_estimated": False,
    }

    user_client.delete(f"{url}/{entry.json()['id']}")
    assert get_mileage(user_client, vehicle) == {
        "last_entry": None,
        "today": None,
        "is_estimated": False,
    }


def test_the_app_stops_calculating_when_the_last_entry_gets_too_old(
    user_client, session, vehicle, monkeypatch
):
    save(session, new_reading(vehicle, reading_date=date(2026, 10, 25), mileage=50_000))

    monkeypatch.setattr("app.dates.today", lambda: date(2026, 12, 24))
    assert get_mileage(user_client, vehicle)["today"] == 50_000

    monkeypatch.setattr("app.dates.today", lambda: date(2026, 12, 25))
    assert get_mileage(user_client, vehicle) == {
        "last_entry": {"date": "2026-10-25", "mileage": 50_000},
        "today": None,
        "is_estimated": False,
    }


def test_every_vehicle_in_the_list_has_its_own_mileage(
    user_client, session, user, vehicle, today
):
    other_vehicle = save(session, new_vehicle(user))
    empty_vehicle = save(session, new_vehicle(user))
    save(session, new_reading(vehicle, reading_date=TODAY, mileage=84_800))
    save(session, new_service(other_vehicle, service_date=TODAY, mileage=121_000))

    vehicles = user_client.get("/api/vehicles").json()

    assert [(each["id"], each["mileage"]["today"]) for each in vehicles] == [
        (vehicle.id, 84_800),
        (other_vehicle.id, 121_000),
        (empty_vehicle.id, None),
    ]


def test_changing_a_vehicle_returns_its_mileage(user_client, session, vehicle, today):
    save(session, new_reading(vehicle, reading_date=TODAY, mileage=84_800))
    values = {
        "make": "Volkswagen",
        "model": "Golf",
        "year": 2019,
        "fuel_type": "diesel",
        "license_plate": "W-12345A",
    }

    response = user_client.put(f"/api/vehicles/{vehicle.id}", json=values)

    assert response.json()["mileage"]["today"] == 84_800
