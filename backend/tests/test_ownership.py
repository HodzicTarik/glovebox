"""Nobody can see or change someone else's vehicle.

This covers every route with a vehicle in its address, also new ones.
"""

import re

import pytest
from helpers import (
    DAY,
    MISSING_ID,
    get_all_routes,
    new_item,
    new_service,
    new_user,
    new_vehicle,
    save,
)
from sqlalchemy import select

from app.models import Base, OdometerReading, ServiceItem


@pytest.fixture
def address_ids(session) -> dict[str, int]:
    """Someone else's vehicle with an entry, an item and a service.

    The names are those in the addresses of the routes.
    """
    vehicle = save(session, new_vehicle(save(session, new_user())))
    entry = save(
        session,
        OdometerReading(vehicle_id=vehicle.id, reading_date=DAY, mileage=50_000),
    )
    item = save(session, new_item(vehicle))
    service = save(session, new_service(vehicle))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item.id))
    return {
        "vehicle_id": vehicle.id,
        "entry_id": entry.id,
        "item_id": item.id,
        "service_id": service.id,
    }


def all_rows(session) -> dict[str, list]:
    return {
        name: sorted(session.execute(select(table)).all(), key=str)
        for name, table in Base.metadata.tables.items()
    }


@pytest.mark.parametrize("exists", [True, False], ids=["someone else's", "missing"])
def test_every_route_refuses_a_vehicle_the_user_does_not_have(
    user_client, session, address_ids, exists
):
    if not exists:
        address_ids["vehicle_id"] = MISSING_ID
    rows = all_rows(session)
    routes = {route for route in get_all_routes() if "{vehicle_id}" in route[1]}
    assert {method for method, _ in routes} >= {"GET", "PUT", "DELETE"}

    for method, path in sorted(routes):
        address = re.sub(r"{(\w+)}", lambda name: str(address_ids[name[1]]), path)
        response = user_client.request(method, address)
        assert response.status_code == 404, f"{method} {path}"
        assert response.json() == {"detail": "Vehicle not found"}, f"{method} {path}"
        assert all_rows(session) == rows, f"{method} {path} changed something"


def test_valid_input_does_not_change_someone_elses_vehicle(
    user_client, session, address_ids
):
    rows = all_rows(session)
    values = {
        "make": "Volkswagen",
        "model": "Golf",
        "year": 2018,
        "fuel_type": "diesel",
        "license_plate": "W-12345A",
    }

    response = user_client.put(
        f"/api/vehicles/{address_ids['vehicle_id']}", json=values
    )

    assert response.status_code == 404
    assert all_rows(session) == rows
