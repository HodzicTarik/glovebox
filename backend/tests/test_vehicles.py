import json

import pytest
from helpers import (
    DAY,
    ids,
    new_item,
    new_reading,
    new_service,
    new_user,
    new_vehicle,
    save,
)
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth import get_own_vehicle
from app.main import app
from app.models import FUEL_TYPES, MaintenanceItem, OdometerReading, Service, Vehicle

GOLF = {
    "make": "Volkswagen",
    "model": "Golf",
    "year": 2018,
    "fuel_type": "diesel",
    "license_plate": "W-12345A",
}
YARIS = {
    "make": "Toyota",
    "model": "Yaris",
    "year": 2015,
    "fuel_type": "petrol",
    "license_plate": "W-67890B",
}

NO_MILEAGE = {
    "mileage": {"last_entry": None, "today": None, "is_estimated": False}
}

# The last allowed values, and the first ones that are refused.
ALLOWED = [
    ("make", "a"),
    ("make", "a" * 100),
    ("model", "a"),
    ("model", "a" * 100),
    ("license_plate", "a"),
    ("license_plate", "a" * 20),
    ("year", 1900),
    ("year", 2100),
    *[("fuel_type", fuel_type) for fuel_type in FUEL_TYPES],
]
REFUSED = [
    *[(field, "") for field in ("make", "model", "license_plate")],
    *[(field, "   ") for field in ("make", "model", "license_plate")],
    *[(field, "a\0b") for field in ("make", "model", "license_plate")],
    *[(field, None) for field in GOLF],
    ("make", "a" * 101),
    ("model", "a" * 101),
    ("license_plate", "a" * 21),
    ("year", 1899),
    ("year", 2101),
    ("year", 2018.5),
    ("fuel_type", "steam"),
    ("fuel_type", "Diesel"),
]


def assert_invalid(response, field: str) -> None:
    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]


# Create


def test_a_new_vehicle_belongs_to_the_logged_in_user(user_client, session, user):
    save(session, new_user())

    response = user_client.post("/api/vehicles", json=GOLF)

    assert response.status_code == 201
    vehicle = session.scalars(select(Vehicle)).one()
    assert response.json() == {"id": vehicle.id} | GOLF | NO_MILEAGE
    assert vehicle.user_id == user.id


def test_a_new_vehicle_has_the_nine_default_items_and_no_mileage(user_client, session):
    vehicle_id = user_client.post("/api/vehicles", json=GOLF).json()["id"]

    items = session.scalars(select(MaintenanceItem).order_by(MaintenanceItem.id)).all()
    # The order in mission.md.
    assert [(item.name, item.kind) for item in items] == [
        ("Engine oil and filter", "regular"),
        ("Air filter", "regular"),
        ("Cabin filter", "regular"),
        ("Timing belt and water pump", "regular"),
        ("Brake fluid", "regular"),
        ("Brake pads", "regular"),
        ("Tires", "regular"),
        ("Registration", "expiry"),
        ("Insurance", "expiry"),
    ]
    for item in items:
        assert item.vehicle_id == vehicle_id
        assert (item.interval_km, item.interval_months) == (None, None)
        assert (item.expiry_date, item.last_price) == (None, None)
        assert item.deleted_at is None
    assert ids(session, OdometerReading) == set()


def test_a_user_can_have_the_same_vehicle_twice(user_client):
    first = user_client.post("/api/vehicles", json=GOLF)
    second = user_client.post("/api/vehicles", json=GOLF)

    assert (first.status_code, second.status_code) == (201, 201)
    assert first.json()["id"] != second.json()["id"]


def test_the_owner_and_the_id_cannot_be_chosen(user_client, session, user):
    other_user = save(session, new_user())
    extra = {"id": 5, "user_id": other_user.id}

    response = user_client.post("/api/vehicles", json=GOLF | extra)

    assert response.status_code == 201
    assert session.scalars(select(Vehicle.user_id)).all() == [user.id]


# Input


@pytest.mark.parametrize(("field", "value"), ALLOWED)
def test_allowed_values(user_client, field, value):
    response = user_client.post("/api/vehicles", json=GOLF | {field: value})

    assert response.status_code == 201
    assert response.json()[field] == value


@pytest.mark.parametrize(("field", "value"), REFUSED)
def test_refused_values(user_client, session, field, value):
    assert_invalid(user_client.post("/api/vehicles", json=GOLF | {field: value}), field)
    assert ids(session, Vehicle) == set()


def test_half_of_a_character_is_refused(user_client):
    # The client can't send it by itself, so the JSON is written here.
    response = user_client.post(
        "/api/vehicles",
        content=json.dumps(GOLF | {"make": "\ud800"}),
        headers={"Content-Type": "application/json"},
    )

    assert_invalid(response, "make")


@pytest.mark.parametrize("field", GOLF)
def test_every_field_is_required(user_client, session, field):
    values = {name: value for name, value in GOLF.items() if name != field}

    assert_invalid(user_client.post("/api/vehicles", json=values), field)
    assert ids(session, Vehicle) == set()


@pytest.mark.parametrize(
    ("field", "length"), [("make", 100), ("model", 100), ("license_plate", 20)]
)
def test_spaces_around_a_text_are_removed_before_the_check(user_client, field, length):
    text = "a" * length

    response = user_client.post("/api/vehicles", json=GOLF | {field: f"  {text} "})

    assert response.status_code == 201
    assert response.json()[field] == text


# List and get


def test_the_list_is_empty_without_vehicles(user_client):
    response = user_client.get("/api/vehicles")

    assert response.status_code == 200
    assert response.json() == []


def test_the_list_has_only_the_users_own_vehicles(user_client, session):
    other_user = save(session, new_user())
    save(session, new_vehicle(other_user))
    yaris = user_client.post("/api/vehicles", json=YARIS).json()
    save(session, new_vehicle(other_user))
    golf = user_client.post("/api/vehicles", json=GOLF).json()

    assert user_client.get("/api/vehicles").json() == [yaris, golf]


def test_a_changed_vehicle_keeps_its_place_in_the_list(user_client):
    first = user_client.post("/api/vehicles", json=GOLF).json()["id"]
    second = user_client.post("/api/vehicles", json=GOLF).json()["id"]

    user_client.put(f"/api/vehicles/{first}", json=YARIS)

    vehicles = user_client.get("/api/vehicles").json()
    assert [vehicle["id"] for vehicle in vehicles] == [first, second]


def test_get_one_vehicle(user_client, session, user, vehicle):
    save(session, new_vehicle(user))

    response = user_client.get(f"/api/vehicles/{vehicle.id}")

    assert response.status_code == 200
    assert response.json() == {"id": vehicle.id} | GOLF | NO_MILEAGE


@pytest.mark.parametrize("method", ["GET", "PUT", "DELETE"])
@pytest.mark.parametrize(
    ("vehicle_id", "status_code"),
    [
        ("abc", 422),
        ("1.5", 422),
        ("-1", 422),
        ("0", 422),
        ("2147483647", 404),
        ("2147483648", 422),
    ],
)
def test_ids_that_no_vehicle_has(user_client, method, vehicle_id, status_code):
    response = user_client.request(method, f"/api/vehicles/{vehicle_id}", json=GOLF)

    assert response.status_code == status_code


# Change


def test_changing_a_vehicle_saves_all_fields(user_client, session, user, vehicle):
    vehicle.mileage_requested_on = DAY
    item = save(session, new_item(vehicle))
    other_vehicle = save(session, new_vehicle(user, model="Corolla"))

    response = user_client.put(f"/api/vehicles/{vehicle.id}", json=YARIS)

    assert response.status_code == 200
    assert response.json() == {"id": vehicle.id} | YARIS | NO_MILEAGE
    assert user_client.get(f"/api/vehicles/{vehicle.id}").json() == response.json()
    # Everything else stays.
    session.expire_all()
    assert vehicle.user_id == user.id
    assert vehicle.mileage_requested_on == DAY
    assert ids(session, MaintenanceItem) == {item.id}
    assert other_vehicle.model == "Corolla"


@pytest.mark.parametrize(("field", "value"), REFUSED)
def test_an_invalid_change_saves_nothing(user_client, vehicle, field, value):
    url = f"/api/vehicles/{vehicle.id}"

    assert_invalid(user_client.put(url, json=YARIS | {field: value}), field)
    assert user_client.get(url).json() == {"id": vehicle.id} | GOLF | NO_MILEAGE


# Delete


def test_deleting_a_vehicle_deletes_only_what_belongs_to_it(
    user_client, session, user, vehicle
):
    other_vehicle = save(session, new_vehicle(user))
    for each in (vehicle, other_vehicle):
        save(session, new_item(each))
        save(session, new_service(each))
        save(session, new_reading(each))

    response = user_client.delete(f"/api/vehicles/{vehicle.id}")

    assert response.status_code == 204
    assert response.content == b""
    assert user_client.get(f"/api/vehicles/{vehicle.id}").status_code == 404
    assert user_client.delete(f"/api/vehicles/{vehicle.id}").status_code == 404
    assert ids(session, Vehicle) == {other_vehicle.id}
    for model in (MaintenanceItem, Service, OdometerReading):
        assert session.scalars(select(model.vehicle_id)).all() == [other_vehicle.id]


# Another request deletes the vehicle at the same time

SAVING = [
    ("PUT", "", YARIS),
    ("POST", "/mileage", {"date": "2026-01-15", "mileage": 50_000}),
    ("POST", "/items", {"name": "Wiper blades", "kind": "regular"}),
    ("POST", "/services", {"date": "2026-01-15", "mileage": 50_000, "note": "Wash"}),
]


@pytest.mark.parametrize(
    ("method", "path", "values"),
    [
        *SAVING,
        ("DELETE", "/mileage/1", None),
        ("PUT", "/items/1", {"name": "Wiper blades", "kind": "regular"}),
        ("DELETE", "/items/1", None),
    ],
)
def test_a_vehicle_that_is_deleted_just_before_saving_is_not_found(
    user_client, session, vehicle, method, path, values
):
    vehicle_id = vehicle.id
    session.execute(delete(Vehicle))
    # The request has already found the vehicle when it is deleted.
    app.dependency_overrides[get_own_vehicle] = lambda: Vehicle(id=vehicle_id)

    response = user_client.request(
        method, f"/api/vehicles/{vehicle_id}{path}", json=values
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Vehicle not found"}


@pytest.mark.parametrize(("method", "path", "values"), SAVING)
def test_a_vehicle_that_is_deleted_right_after_saving_still_gives_a_response(
    user_client, session, vehicle, monkeypatch, method, path, values
):
    commit = Session.commit

    def commit_and_delete_vehicle(api_session):
        commit(api_session)
        session.execute(delete(Vehicle))

    monkeypatch.setattr(Session, "commit", commit_and_delete_vehicle)

    response = user_client.request(
        method, f"/api/vehicles/{vehicle.id}{path}", json=values
    )

    assert response.status_code in (200, 201)
    assert response.json().items() >= values.items()
