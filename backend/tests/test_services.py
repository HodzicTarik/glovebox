from datetime import UTC, date, datetime

import pytest
from helpers import (
    MISSING_ID,
    ids,
    new_item,
    new_reading,
    new_service,
    new_user,
    new_vehicle,
    save,
)

from app.models import MaintenanceItem, Service, ServiceItem

# Today is 24 December 2026 in all tests of this file.
pytestmark = pytest.mark.usefixtures("today")

OIL_CHANGE = {
    "date": "2026-09-24",
    "mileage": 81_400,
    "price": "189.90",
    "note": "Oil 5W-30, new wiper blades",
}
# The shortest input that is allowed.
REPAIR = {"date": "2026-09-24", "mileage": 81_400, "note": "New door lock"}


@pytest.fixture
def oil(session, vehicle) -> MaintenanceItem:
    return save(session, new_item(vehicle, name="Oil", interval_km=15_000))


@pytest.fixture
def wipers(session, vehicle) -> MaintenanceItem:
    return save(session, new_item(vehicle, name="Wiper blades"))


def log(client, vehicle, values: dict, **changes):
    return client.post(f"/api/vehicles/{vehicle.id}/services", json=values | changes)


def get_list(client, vehicle) -> list[dict]:
    response = client.get(f"/api/vehicles/{vehicle.id}/services")
    assert response.status_code == 200
    return response.json()


def get_items(client, vehicle) -> dict[str, dict]:
    items = client.get(f"/api/vehicles/{vehicle.id}/items").json()
    return {item["name"]: item for item in items}


def assert_invalid(response, *field: str) -> None:
    assert response.status_code == 422
    errors = [error["loc"] for error in response.json()["detail"]]
    assert errors == [["body", *field]]


# Log and list


def test_log_a_service(user_client, session, vehicle, oil, wipers):
    save(session, new_item(vehicle, name="Not done"))

    response = log(user_client, vehicle, OIL_CHANGE, item_ids=[wipers.id, oil.id])

    assert response.status_code == 201
    assert response.json() == OIL_CHANGE | {
        "id": response.json()["id"],
        "items": [
            {"id": oil.id, "name": "Oil", "is_deleted": False},
            {"id": wipers.id, "name": "Wiper blades", "is_deleted": False},
        ],
    }
    assert get_list(user_client, vehicle) == [response.json()]


def test_a_service_with_only_a_note(user_client, vehicle):
    response = log(user_client, vehicle, REPAIR)

    assert response.status_code == 201
    expected = REPAIR | {"id": response.json()["id"], "price": None, "items": []}
    assert response.json() == expected
    assert get_list(user_client, vehicle) == [expected]


@pytest.mark.parametrize("note", [None, "", "   "])
def test_a_service_with_only_an_item(user_client, vehicle, oil, note):
    response = log(user_client, vehicle, REPAIR, note=note, item_ids=[oil.id])

    assert response.status_code == 201
    assert response.json()["note"] is None
    assert [item["id"] for item in response.json()["items"]] == [oil.id]


@pytest.mark.parametrize(
    "changes", [{"note": None}, {"note": ""}, {"note": "  \n "}, {"price": 10}]
)
def test_a_service_needs_an_item_or_a_note(user_client, session, vehicle, changes):
    values = {"date": "2026-09-24", "mileage": 81_400, "item_ids": []}

    assert_invalid(log(user_client, vehicle, values, **changes))
    assert ids(session, Service) == set()


def test_the_list_has_only_the_services_of_this_vehicle_newest_first(
    user_client, session, user, vehicle, oil
):
    assert get_list(user_client, vehicle) == []
    other_vehicle = save(session, new_vehicle(user))
    save(session, new_service(other_vehicle))
    for day, mileage in [
        ("2026-10-01", 82_000),
        ("2026-12-01", 84_000),
        ("2026-11-01", 83_000),
        ("2026-11-01", 83_040),
    ]:
        response = log(
            user_client, vehicle, REPAIR, date=day, mileage=mileage, item_ids=[oil.id]
        )
        assert response.status_code == 201

    services = get_list(user_client, vehicle)

    assert [(service["date"], service["mileage"]) for service in services] == [
        ("2026-12-01", 84_000),
        ("2026-11-01", 83_040),
        ("2026-11-01", 83_000),
        ("2026-10-01", 82_000),
    ]
    assert all(len(service["items"]) == 1 for service in services)


def test_a_past_service_shows_changed_and_deleted_items(
    user_client, vehicle, oil, wipers
):
    log(user_client, vehicle, OIL_CHANGE, item_ids=[oil.id, wipers.id])
    url = f"/api/vehicles/{vehicle.id}/items"

    user_client.put(f"{url}/{oil.id}", json={"name": "Engine oil", "kind": "regular"})
    user_client.delete(f"{url}/{wipers.id}")

    assert get_list(user_client, vehicle)[0]["items"] == [
        {"id": oil.id, "name": "Engine oil", "is_deleted": False},
        {"id": wipers.id, "name": "Wiper blades", "is_deleted": True},
    ]


# Input


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("date", "2026-12-24"),
        ("mileage", 0),
        ("mileage", 9_999_999),
        ("price", "0.00"),
        ("price", "99999999.99"),
        ("note", "a" * 2_000),
        ("note", "Two\nlines"),
    ],
)
def test_allowed_values(user_client, vehicle, field, value):
    response = log(user_client, vehicle, REPAIR, **{field: value})

    assert response.status_code == 201
    assert response.json()[field] == value


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("date", "2026-12-25"),
        ("date", "24.09.2026"),
        ("date", None),
        ("mileage", -1),
        ("mileage", 10_000_000),
        ("mileage", None),
        ("price", -0.01),
        ("price", 100_000_000),
        ("price", 1.001),
        ("note", "a" * 2_001),
        ("note", "a\0b"),
        ("item_ids", None),
        ("item_ids", 1),
    ],
)
def test_refused_values(user_client, session, vehicle, field, value):
    assert_invalid(log(user_client, vehicle, REPAIR, **{field: value}), field)
    assert ids(session, Service) == set()


@pytest.mark.parametrize("field", ["date", "mileage"])
def test_the_date_and_the_mileage_are_required(user_client, vehicle, field):
    values = {name: value for name, value in REPAIR.items() if name != field}

    assert_invalid(log(user_client, vehicle, values), field)


def test_spaces_around_a_note_are_removed(user_client, vehicle):
    response = log(user_client, vehicle, REPAIR, note=f"  {'a' * 2_000} ")

    assert response.json()["note"] == "a" * 2_000


@pytest.mark.parametrize("price", [189.9, "189.9", "189.90"])
def test_a_price_is_sent_back_as_text_with_two_decimals(user_client, vehicle, price):
    assert log(user_client, vehicle, REPAIR, price=price).json()["price"] == "189.90"


# Items that can be ticked


def test_an_id_that_is_sent_twice_counts_once(user_client, session, vehicle, oil):
    response = log(user_client, vehicle, OIL_CHANGE, item_ids=[oil.id, oil.id])

    assert response.status_code == 201
    assert [item["id"] for item in response.json()["items"]] == [oil.id]


def test_items_that_cannot_be_ticked_all_give_the_same_answer(
    user_client, session, user, vehicle, oil
):
    own_other_vehicle = save(session, new_vehicle(user))
    foreign_vehicle = save(session, new_vehicle(save(session, new_user())))
    deleted_at = datetime(2026, 12, 1, tzinfo=UTC)
    refused = [
        save(session, new_item(vehicle, name="Deleted", deleted_at=deleted_at)).id,
        save(session, new_item(vehicle, name="Insurance", kind="expiry")).id,
        save(session, new_item(own_other_vehicle)).id,
        save(session, new_item(foreign_vehicle)).id,
        MISSING_ID,
    ]

    for item_id in refused:
        # Together with an item that can be ticked, nothing is saved either.
        for item_ids in ([item_id], [oil.id, item_id]):
            response = log(user_client, vehicle, OIL_CHANGE, item_ids=item_ids)
            assert response.status_code == 422
            assert response.json() == {
                "detail": [
                    {
                        "type": "value_error",
                        "loc": ["body", "item_ids"],
                        "msg": "Only current regular items of this vehicle can be "
                        "ticked",
                    }
                ]
            }
    assert ids(session, Service) == set()


@pytest.mark.parametrize("item_id", [0, -1, 2_147_483_648, "abc", None])
def test_an_invalid_item_id_is_refused(user_client, session, vehicle, item_id):
    response = log(user_client, vehicle, OIL_CHANGE, item_ids=[item_id])

    assert response.status_code == 422
    assert response.json()["detail"][0]["loc"][:2] == ["body", "item_ids"]
    assert ids(session, Service) == set()


def test_a_very_long_list_of_items_is_refused(user_client, vehicle):
    # More ids than PostgreSQL accepts in one query.
    response = log(user_client, vehicle, OIL_CHANGE, item_ids=list(range(1, 70_001)))

    assert_invalid(response, "item_ids")


# The mileage of a service


@pytest.mark.parametrize("new_entry", [new_reading, new_service])
@pytest.mark.parametrize(
    ("day", "mileage", "allowed"),
    [
        (
            "2026-11-01",
            84_001,
            "between 82,000 km (2026-10-01) and 84,000 km (2026-12-01)",
        ),
        ("2026-12-20", 83_900, "at least 84,000 km (2026-12-01)"),
        ("2026-09-01", 82_500, "at most 82,000 km (2026-10-01)"),
    ],
)
def test_a_mileage_that_does_not_fit_is_refused(
    user_client, session, vehicle, oil, new_entry, day, mileage, allowed
):
    name = "reading_date" if new_entry is new_reading else "service_date"
    for entry_day, entry_mileage in [
        (date(2026, 10, 1), 82_000),
        (date(2026, 12, 1), 84_000),
    ]:
        entry = new_entry(vehicle, mileage=entry_mileage, **{name: entry_day})
        save(session, entry)
    before = get_list(user_client, vehicle)

    response = log(
        user_client, vehicle, OIL_CHANGE, date=day, mileage=mileage, item_ids=[oil.id]
    )

    assert response.status_code == 409
    assert response.json() == {"detail": f"The mileage has to be {allowed}"}
    assert get_list(user_client, vehicle) == before
    assert get_items(user_client, vehicle)["Oil"]["last_done_on"] is None


def test_a_service_can_have_the_date_of_another_entry(user_client, session, vehicle):
    save(
        session,
        new_reading(vehicle, reading_date=date(2026, 9, 24), mileage=81_500),
    )

    for mileage in (81_400, 81_400, 81_600):
        assert log(user_client, vehicle, REPAIR, mileage=mileage).status_code == 201
    assert len(get_list(user_client, vehicle)) == 3


def test_the_mileage_of_a_service_counts_as_an_entry(user_client, vehicle):
    url = f"/api/vehicles/{vehicle.id}"
    log(user_client, vehicle, REPAIR, date="2026-11-14", mileage=50_000)
    log(user_client, vehicle, REPAIR, date="2026-12-14", mileage=50_300)

    # 10 km a day, and 10 days have passed.
    assert user_client.get(url).json()["mileage"] == {
        "last_entry": {"date": "2026-12-14", "mileage": 50_300},
        "today": 50_400,
        "is_estimated": True,
    }
    entry = {"date": "2026-12-20", "mileage": 50_299}
    assert user_client.post(f"{url}/mileage", json=entry).status_code == 409


# The effect on the statuses


def test_a_service_gives_only_the_ticked_items_a_new_due_date(
    user_client, session, vehicle, oil
):
    fluid = save(session, new_item(vehicle, name="Brake fluid", interval_months=24))
    save(session, new_item(vehicle, name="Air filter", interval_months=24))
    before = get_items(user_client, vehicle)
    assert {item["status"] for item in before.values()} == {"unknown"}

    log(
        user_client,
        vehicle,
        OIL_CHANGE,
        date="2026-12-01",
        item_ids=[oil.id, fluid.id],
    )

    after = get_items(user_client, vehicle)
    assert after["Air filter"] == before["Air filter"]
    assert (after["Oil"]["status"], after["Oil"]["due_mileage"]) == ("ok", 96_400)
    assert after["Brake fluid"]["status"] == "ok"
    assert after["Brake fluid"]["due_date"] == "2028-12-01"


def test_an_older_service_does_not_replace_a_newer_one(user_client, vehicle, oil):
    log(user_client, vehicle, OIL_CHANGE, item_ids=[oil.id])
    before = get_items(user_client, vehicle)

    older = {"date": "2025-09-24", "mileage": 66_000, "item_ids": [oil.id]}
    assert log(user_client, vehicle, older).status_code == 201

    assert get_items(user_client, vehicle) == before
    assert before["Oil"]["last_done_on"] == "2026-09-24"


def test_a_service_with_only_a_note_changes_no_item(user_client, vehicle, oil):
    before = get_items(user_client, vehicle)

    log(user_client, vehicle, REPAIR)

    assert get_items(user_client, vehicle) == before


def test_a_refused_service_leaves_no_ticked_items(user_client, session, vehicle, oil):
    log(user_client, vehicle, OIL_CHANGE, item_ids=[oil.id, MISSING_ID])

    assert ids(session, Service) == set()
    assert session.query(ServiceItem).count() == 0
