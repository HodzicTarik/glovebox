import pytest
from helpers import ids, new_item, new_service, new_vehicle, save
from sqlalchemy import select

from app.models import MaintenanceItem, ServiceItem

NAME_IS_TAKEN = {"detail": "This vehicle already has an item with this name"}
NOT_FOUND = {"detail": "Item not found"}

EMPTY = {
    "interval_km": None,
    "interval_months": None,
    "expiry_date": None,
    "last_price": None,
}
BRAKE_PADS = EMPTY | {
    "name": "Brake pads",
    "kind": "regular",
    "interval_km": 30_000,
    "interval_months": 24,
}
VIGNETTE = EMPTY | {
    "name": "Motorway vignette",
    "kind": "expiry",
    "expiry_date": "2027-01-31",
    "last_price": "103.80",
}


# These have their own tests in test_status.py.
CALCULATED = {
    "status",
    "is_estimated",
    "last_done_on",
    "last_done_mileage",
    "due_date",
    "due_mileage",
    "days_left",
    "km_left",
}


def saved_fields(item: dict) -> dict:
    """Return an item of a response without the calculated fields."""
    assert item.keys() >= CALCULATED
    return {name: value for name, value in item.items() if name not in CALCULATED}


def items_url(vehicle) -> str:
    return f"/api/vehicles/{vehicle.id}/items"


def add(client, vehicle, values: dict, **changes):
    return client.post(items_url(vehicle), json=values | changes)


def change(client, vehicle, item_id: int, values: dict, **changes):
    return client.put(f"{items_url(vehicle)}/{item_id}", json=values | changes)


def delete(client, vehicle, item_id: int):
    return client.delete(f"{items_url(vehicle)}/{item_id}")


def get_list(client, vehicle) -> list[dict]:
    response = client.get(items_url(vehicle))
    assert response.status_code == 200
    return response.json()


def add_and_delete(client, vehicle, values: dict, **changes) -> int:
    """Return the id of a new item that is deleted again."""
    item_id = add(client, vehicle, values, **changes).json()["id"]
    assert delete(client, vehicle, item_id).status_code == 204
    return item_id


def assert_invalid(response, field: str) -> None:
    assert response.status_code == 422
    assert [error["loc"] for error in response.json()["detail"]] == [["body", field]]


# Add and list


@pytest.mark.parametrize("values", [BRAKE_PADS, VIGNETTE], ids=["regular", "expiry"])
def test_add_an_item(user_client, vehicle, values):
    response = add(user_client, vehicle, values)

    assert response.status_code == 201
    assert saved_fields(response.json()) == values | {"id": response.json()["id"]}
    assert get_list(user_client, vehicle) == [response.json()]


@pytest.mark.parametrize("kind", ["regular", "expiry"])
def test_only_the_name_and_the_kind_are_required(user_client, vehicle, kind):
    values = {"name": "Something", "kind": kind}

    response = user_client.post(items_url(vehicle), json=values)

    assert response.status_code == 201
    expected = EMPTY | values | {"id": response.json()["id"]}
    assert saved_fields(response.json()) == expected
    for field in values:
        rest = {name: value for name, value in values.items() if name != field}
        assert_invalid(user_client.post(items_url(vehicle), json=rest), field)


def test_the_list_has_only_the_items_of_this_vehicle_in_order(
    user_client, session, user, vehicle
):
    assert get_list(user_client, vehicle) == []
    other_vehicle = save(session, new_vehicle(user))
    save(session, new_item(other_vehicle))
    first = add(user_client, vehicle, VIGNETTE).json()
    second = add(user_client, vehicle, BRAKE_PADS).json()

    # A change doesn't move an item.
    first = change(user_client, vehicle, first["id"], VIGNETTE, name="Toll").json()

    assert get_list(user_client, vehicle) == [first, second]


def test_the_default_items_can_be_changed_and_deleted(user_client):
    golf = {
        "make": "Volkswagen",
        "model": "Golf",
        "year": 2018,
        "fuel_type": "diesel",
        "license_plate": "W-12345A",
    }
    vehicle_id = user_client.post("/api/vehicles", json=golf).json()["id"]
    url = f"/api/vehicles/{vehicle_id}/items"
    items = [saved_fields(item) for item in user_client.get(url).json()]
    assert len(items) == 9
    oil, insurance = items[0], items[8]

    oil |= {"interval_km": 15_000, "interval_months": 12}
    insurance |= {"expiry_date": "2027-07-12", "last_price": "640.00"}
    for item in (oil, insurance):
        response = user_client.put(f"{url}/{item['id']}", json=item)
        assert response.status_code == 200
        assert saved_fields(response.json()) == item
    for item in items[1:8]:
        assert user_client.delete(f"{url}/{item['id']}").status_code == 204

    items = [saved_fields(item) for item in user_client.get(url).json()]
    assert items == [oil, insurance]


# Input


@pytest.mark.parametrize(
    ("values", "field", "value"),
    [
        (BRAKE_PADS, "name", "a"),
        (BRAKE_PADS, "name", "a" * 100),
        (BRAKE_PADS, "interval_km", 1),
        (BRAKE_PADS, "interval_km", 1_000_000),
        (BRAKE_PADS, "interval_months", 1),
        (BRAKE_PADS, "interval_months", 600),
        (VIGNETTE, "last_price", "0.00"),
        (VIGNETTE, "last_price", "99999999.99"),
        # A date in the past is allowed.
        (VIGNETTE, "expiry_date", "2020-02-29"),
    ],
)
def test_allowed_values(user_client, vehicle, values, field, value):
    response = add(user_client, vehicle, values, **{field: value})

    assert response.status_code == 201
    assert response.json()[field] == value


@pytest.mark.parametrize(
    ("values", "field", "value"),
    [
        (BRAKE_PADS, "name", ""),
        (BRAKE_PADS, "name", "   "),
        (BRAKE_PADS, "name", "a" * 101),
        (BRAKE_PADS, "name", "a\0b"),
        (BRAKE_PADS, "name", None),
        (BRAKE_PADS, "interval_km", 0),
        (BRAKE_PADS, "interval_km", 1_000_001),
        (BRAKE_PADS, "interval_months", 0),
        (BRAKE_PADS, "interval_months", 601),
        (BRAKE_PADS, "interval_months", 1.5),
        (VIGNETTE, "last_price", -0.01),
        (VIGNETTE, "last_price", 100_000_000),
        (VIGNETTE, "last_price", 1.001),
        (VIGNETTE, "last_price", "NaN"),
        (VIGNETTE, "last_price", "Infinity"),
        (VIGNETTE, "expiry_date", "2027-02-29"),
        # Fields of the other kind
        (BRAKE_PADS, "expiry_date", "2027-01-31"),
        (BRAKE_PADS, "last_price", 0),
        (VIGNETTE, "interval_km", 30_000),
        (VIGNETTE, "interval_months", 12),
    ],
)
def test_refused_values(user_client, session, vehicle, values, field, value):
    assert_invalid(add(user_client, vehicle, values, **{field: value}), field)
    assert ids(session, MaintenanceItem) == set()

    item = add(user_client, vehicle, values).json()
    response = change(user_client, vehicle, item["id"], values, **{field: value})
    assert_invalid(response, field)
    assert get_list(user_client, vehicle) == [item]


@pytest.mark.parametrize("kind", ["Regular", "other", "", None])
def test_an_unknown_kind_gives_only_one_error(user_client, vehicle, kind):
    assert_invalid(add(user_client, vehicle, BRAKE_PADS, kind=kind), "kind")


@pytest.mark.parametrize("price", [103.8, "103.8", "103.80"])
def test_a_price_is_sent_back_as_text_with_two_decimals(user_client, vehicle, price):
    response = add(user_client, vehicle, VIGNETTE, last_price=price)

    assert response.json()["last_price"] == "103.80"


# Names


@pytest.mark.parametrize("name", ["Brake pads", "BRAKE PADS", "  brake pads "])
def test_a_name_can_be_used_only_once(user_client, vehicle, name):
    brake_pads = add(user_client, vehicle, BRAKE_PADS).json()
    vignette = add(user_client, vehicle, VIGNETTE).json()

    # The kind doesn't matter.
    for response in (
        add(user_client, vehicle, BRAKE_PADS, name=name),
        add(user_client, vehicle, VIGNETTE, name=name),
        change(user_client, vehicle, vignette["id"], VIGNETTE, name=name),
    ):
        assert response.status_code == 409
        assert response.json() == NAME_IS_TAKEN
    assert get_list(user_client, vehicle) == [brake_pads, vignette]


def test_an_item_can_keep_its_name_with_other_uppercase_letters(user_client, vehicle):
    item_id = add(user_client, vehicle, BRAKE_PADS).json()["id"]

    response = change(user_client, vehicle, item_id, BRAKE_PADS, name="BRAKE pads")

    assert response.status_code == 200
    assert response.json()["name"] == "BRAKE pads"


def test_another_vehicle_can_have_the_same_name(user_client, session, user, vehicle):
    other_vehicle = save(session, new_vehicle(user))

    assert add(user_client, vehicle, BRAKE_PADS).status_code == 201
    assert add(user_client, other_vehicle, BRAKE_PADS).status_code == 201


# Change


def test_a_field_that_is_left_out_becomes_empty(user_client, vehicle):
    item_id = add(user_client, vehicle, BRAKE_PADS).json()["id"]
    values = {"name": "Brake pads", "kind": "regular", "interval_km": 40_000}

    response = user_client.put(f"{items_url(vehicle)}/{item_id}", json=values)

    assert response.status_code == 200
    assert saved_fields(response.json()) == EMPTY | values | {"id": item_id}
    assert get_list(user_client, vehicle) == [response.json()]


def test_renewing_an_expiry_item_replaces_the_date_and_the_price(user_client, vehicle):
    item_id = add(user_client, vehicle, VIGNETTE).json()["id"]
    renewed = VIGNETTE | {"expiry_date": "2028-01-31", "last_price": "106.80"}

    assert change(user_client, vehicle, item_id, renewed).status_code == 200
    items = [saved_fields(item) for item in get_list(user_client, vehicle)]
    assert items == [renewed | {"id": item_id}]


@pytest.mark.parametrize(
    ("values", "kind"), [(BRAKE_PADS, "expiry"), (VIGNETTE, "regular")]
)
def test_the_kind_cannot_be_changed(user_client, vehicle, values, kind):
    item = add(user_client, vehicle, values).json()

    response = change(
        user_client, vehicle, item["id"], EMPTY, name=values["name"], kind=kind
    )

    assert response.status_code == 409
    assert response.json() == {"detail": "The kind of an item can't be changed"}
    assert get_list(user_client, vehicle) == [item]


# Delete


def test_a_deleted_item_is_hidden_but_stays_in_past_services(
    user_client, session, vehicle
):
    item_id = add(user_client, vehicle, BRAKE_PADS).json()["id"]
    vignette = add(user_client, vehicle, VIGNETTE).json()
    service = save(session, new_service(vehicle))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item_id))

    response = delete(user_client, vehicle, item_id)

    assert response.status_code == 204
    assert response.content == b""
    assert get_list(user_client, vehicle) == [vignette]
    assert session.scalars(select(ServiceItem.maintenance_item_id)).all() == [item_id]
    for again in (
        delete(user_client, vehicle, item_id),
        change(user_client, vehicle, item_id, BRAKE_PADS),
    ):
        assert again.status_code == 404
        assert again.json() == NOT_FOUND


# A deleted item comes back


def test_adding_a_deleted_item_brings_it_back_with_its_history(
    user_client, session, vehicle
):
    item_id = add(user_client, vehicle, BRAKE_PADS).json()["id"]
    vignette = add(user_client, vehicle, VIGNETTE).json()
    service = save(session, new_service(vehicle))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item_id))
    delete(user_client, vehicle, item_id)
    values = {"name": "brake PADS", "kind": "regular", "interval_km": 40_000}

    response = user_client.post(items_url(vehicle), json=values)

    # It has the new values, also the empty ones, and its old place in the list.
    assert response.status_code == 201
    assert saved_fields(response.json()) == EMPTY | values | {"id": item_id}
    assert get_list(user_client, vehicle) == [response.json(), vignette]
    assert session.scalars(select(ServiceItem.maintenance_item_id)).all() == [item_id]
    assert ids(session, MaintenanceItem) == {item_id, vignette["id"]}


def test_a_deleted_expiry_item_comes_back_with_the_new_values(user_client, vehicle):
    item_id = add_and_delete(user_client, vehicle, VIGNETTE)

    response = add(user_client, vehicle, VIGNETTE, expiry_date="2028-01-31")

    renewed = VIGNETTE | {"id": item_id, "expiry_date": "2028-01-31"}
    assert saved_fields(response.json()) == renewed


def test_with_another_kind_it_is_a_new_item(user_client, vehicle):
    deleted_id = add_and_delete(user_client, vehicle, BRAKE_PADS)

    response = add(user_client, vehicle, VIGNETTE, name="Brake pads")

    assert response.status_code == 201
    assert response.json()["id"] != deleted_id
    assert delete(user_client, vehicle, deleted_id).status_code == 404


def test_the_item_that_was_deleted_last_comes_back(user_client, vehicle):
    first = add(user_client, vehicle, BRAKE_PADS, name="First").json()["id"]
    second = add(user_client, vehicle, BRAKE_PADS, name="Second").json()["id"]
    # Both get the same name before they are deleted, the older one last.
    for item_id in (second, first):
        change(user_client, vehicle, item_id, BRAKE_PADS)
        delete(user_client, vehicle, item_id)

    assert add(user_client, vehicle, BRAKE_PADS).json()["id"] == first
    delete(user_client, vehicle, first)
    assert add(user_client, vehicle, BRAKE_PADS).json()["id"] == first


def test_a_deleted_item_stays_deleted_if_its_name_is_taken(user_client, vehicle):
    deleted_id = add_and_delete(user_client, vehicle, BRAKE_PADS)
    current = add(user_client, vehicle, VIGNETTE, name="Brake pads").json()

    response = add(user_client, vehicle, BRAKE_PADS)

    assert response.status_code == 409
    assert response.json() == NAME_IS_TAKEN
    assert get_list(user_client, vehicle) == [current]
    assert delete(user_client, vehicle, deleted_id).status_code == 404


def test_changing_a_name_does_not_bring_an_item_back(user_client, vehicle):
    deleted_id = add_and_delete(user_client, vehicle, BRAKE_PADS)
    item_id = add(user_client, vehicle, BRAKE_PADS, name="Brakes").json()["id"]

    response = change(user_client, vehicle, item_id, BRAKE_PADS)

    assert saved_fields(response.json()) == BRAKE_PADS | {"id": item_id}
    assert [item["id"] for item in get_list(user_client, vehicle)] == [item_id]
    assert delete(user_client, vehicle, deleted_id).status_code == 404


def test_a_deleted_item_of_another_vehicle_does_not_come_back(
    user_client, session, user, vehicle
):
    other_vehicle = save(session, new_vehicle(user))
    deleted_id = add_and_delete(user_client, other_vehicle, BRAKE_PADS)

    assert add(user_client, vehicle, BRAKE_PADS).json()["id"] != deleted_id
    assert get_list(user_client, other_vehicle) == []


# Items of other vehicles


def test_an_item_of_another_vehicle_is_not_found(user_client, session, user, vehicle):
    other_vehicle = save(session, new_vehicle(user))
    item = add(user_client, other_vehicle, BRAKE_PADS).json()

    for response in (
        change(user_client, vehicle, item["id"], VIGNETTE),
        change(user_client, vehicle, item["id"], BRAKE_PADS, name="Changed"),
        delete(user_client, vehicle, item["id"]),
    ):
        assert response.status_code == 404
        assert response.json() == NOT_FOUND
    assert get_list(user_client, other_vehicle) == [item]


@pytest.mark.parametrize("item_id", ["abc", "0", "2147483648"])
def test_an_invalid_item_id_gives_422(user_client, vehicle, item_id):
    assert delete(user_client, vehicle, item_id).status_code == 422
    assert change(user_client, vehicle, item_id, BRAKE_PADS).status_code == 422
