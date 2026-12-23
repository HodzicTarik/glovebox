from datetime import UTC, date, datetime
from decimal import Decimal

import pytest
from helpers import MISSING_ID, ids, new_user, new_vehicle, save
from sqlalchemy import delete, insert, select
from sqlalchemy.exc import IntegrityError

from app.models import (
    MaintenanceItem,
    OdometerReading,
    Service,
    ServiceItem,
    User,
    Vehicle,
)

DAY = date(2026, 1, 15)
NOW = datetime(2026, 1, 15, 8, 30, tzinfo=UTC)


def new_item(vehicle: Vehicle, **changes) -> MaintenanceItem:
    values = {"vehicle_id": vehicle.id, "name": "Brake fluid", "kind": "regular"}
    return MaintenanceItem(**values | changes)


def new_service(vehicle: Vehicle, **changes) -> Service:
    values = {"vehicle_id": vehicle.id, "service_date": DAY, "mileage": 50_000}
    return Service(**values | changes)


def tick(session, service: Service, item: MaintenanceItem) -> None:
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item.id))


def ticked(session) -> set[tuple[int, int]]:
    """Return all rows of service_items as pairs of service and item."""
    rows = session.execute(
        select(ServiceItem.service_id, ServiceItem.maintenance_item_id)
    )
    return {tuple(row) for row in rows}


# maintenance_items: kinds and their fields


@pytest.mark.parametrize("kind", ["interval", "Regular", ""])
def test_an_unknown_kind_is_refused(vehicle, assert_refused, kind):
    assert_refused(new_item(vehicle, kind=kind), "ck_maintenance_items_kind_known")


@pytest.mark.parametrize("column", ["interval_km", "interval_months"])
@pytest.mark.parametrize("value", [0, -1])
def test_an_interval_must_be_positive(vehicle, assert_refused, column, value):
    assert_refused(
        new_item(vehicle, **{column: value}),
        f"ck_maintenance_items_{column}_positive",
    )


def test_the_price_of_an_item_cannot_be_negative(vehicle, assert_refused):
    assert_refused(
        new_item(vehicle, kind="expiry", last_price=Decimal("-0.01")),
        "ck_maintenance_items_last_price_not_negative",
    )


@pytest.mark.parametrize(
    ("kind", "field"),
    [
        ("regular", {"expiry_date": DAY}),
        ("regular", {"last_price": Decimal("60.00")}),
        ("expiry", {"interval_km": 15_000}),
        ("expiry", {"interval_months": 12}),
    ],
)
def test_a_field_of_the_other_kind_is_refused(vehicle, assert_refused, kind, field):
    assert_refused(
        new_item(vehicle, kind=kind, **field), "ck_maintenance_items_fields_match_kind"
    )


@pytest.mark.parametrize(
    "fields",
    [
        {"kind": "regular"},
        {"kind": "regular", "interval_km": 1},
        {"kind": "regular", "interval_months": 1},
        {"kind": "regular", "interval_km": 15_000, "interval_months": 12},
        {"kind": "expiry"},
        {"kind": "expiry", "expiry_date": DAY},
        {"kind": "expiry", "last_price": Decimal("0.00")},
        {"kind": "expiry", "expiry_date": DAY, "last_price": Decimal("640.55")},
    ],
)
def test_the_fields_of_the_own_kind_are_accepted(session, vehicle, fields):
    item = save(session, new_item(vehicle, **fields))

    session.refresh(item)
    assert {column: getattr(item, column) for column in fields} == fields


@pytest.mark.parametrize("column", ["vehicle_id", "name", "kind"])
def test_required_item_columns(vehicle, assert_refused, column):
    assert_refused(new_item(vehicle, **{column: None}), column)


def test_an_item_needs_an_existing_vehicle(vehicle, assert_refused):
    assert_refused(
        new_item(vehicle, vehicle_id=MISSING_ID),
        "fk_maintenance_items_vehicle_id_vehicles",
    )


# maintenance_items: names


@pytest.mark.parametrize("name", ["Brake fluid", "BRAKE Fluid"])
def test_two_current_items_cannot_share_a_name(session, vehicle, assert_refused, name):
    save(session, new_item(vehicle))

    assert_refused(new_item(vehicle, name=name), "uq_maintenance_items_current_name")


def test_the_name_of_a_deleted_item_can_be_used_again(session, vehicle):
    save(session, new_item(vehicle, deleted_at=NOW))
    save(session, new_item(vehicle, deleted_at=NOW))

    save(session, new_item(vehicle))


def test_two_vehicles_can_have_items_with_the_same_name(session, user, vehicle):
    other_vehicle = save(session, new_vehicle(user))

    save(session, new_item(vehicle))
    save(session, new_item(other_vehicle))


# services


def test_the_mileage_of_a_service_cannot_be_negative(vehicle, assert_refused):
    assert_refused(new_service(vehicle, mileage=-1), "ck_services_mileage_not_negative")


def test_the_price_of_a_service_cannot_be_negative(vehicle, assert_refused):
    assert_refused(
        new_service(vehicle, price=Decimal("-0.01")), "ck_services_price_not_negative"
    )


def test_price_and_note_are_optional(session, vehicle):
    service = save(session, new_service(vehicle, mileage=0))

    session.refresh(service)
    assert (service.price, service.note) == (None, None)


def test_price_and_note_are_saved(session, vehicle):
    service = save(
        session, new_service(vehicle, price=Decimal("189.90"), note="New filter")
    )

    session.refresh(service)
    assert (service.price, service.note) == (Decimal("189.90"), "New filter")


@pytest.mark.parametrize("column", ["vehicle_id", "service_date", "mileage"])
def test_required_service_columns(vehicle, assert_refused, column):
    assert_refused(new_service(vehicle, **{column: None}), column)


def test_a_service_needs_an_existing_vehicle(vehicle, assert_refused):
    assert_refused(
        new_service(vehicle, vehicle_id=MISSING_ID), "fk_services_vehicle_id_vehicles"
    )


def test_two_services_and_a_reading_can_have_the_same_date(session, vehicle):
    save(session, new_service(vehicle))
    save(session, new_service(vehicle))
    save(
        session,
        OdometerReading(vehicle_id=vehicle.id, reading_date=DAY, mileage=50_000),
    )


# service_items


def test_services_and_items_are_many_to_many(session, vehicle):
    fluid = save(session, new_item(vehicle))
    pads = save(session, new_item(vehicle, name="Brake pads"))
    first = save(session, new_service(vehicle))
    second = save(session, new_service(vehicle, mileage=80_000))

    tick(session, first, fluid)
    tick(session, first, pads)
    tick(session, second, fluid)

    assert ticked(session) == {
        (first.id, fluid.id),
        (first.id, pads.id),
        (second.id, fluid.id),
    }


def test_an_item_is_ticked_only_once_per_service(session, vehicle, assert_refused):
    item = save(session, new_item(vehicle))
    service = save(session, new_service(vehicle))
    tick(session, service, item)
    # Otherwise SQLAlchemy warns about the duplicate before the database does.
    session.expunge_all()

    assert_refused(
        ServiceItem(service_id=service.id, maintenance_item_id=item.id),
        "pk_service_items",
    )


@pytest.mark.parametrize("column", ["service_id", "maintenance_item_id"])
def test_a_ticked_item_needs_an_existing_service_and_item(
    session, vehicle, assert_refused, column
):
    valid = {
        "service_id": save(session, new_service(vehicle)).id,
        "maintenance_item_id": save(session, new_item(vehicle)).id,
    }
    parent = {"service_id": "services", "maintenance_item_id": "maintenance_items"}

    assert_refused(
        ServiceItem(**valid | {column: MISSING_ID}),
        f"fk_service_items_{column}_{parent[column]}",
    )


@pytest.mark.parametrize("column", ["service_id", "maintenance_item_id"])
def test_required_service_item_columns(session, vehicle, column):
    valid = {
        "service_id": save(session, new_service(vehicle)).id,
        "maintenance_item_id": save(session, new_item(vehicle)).id,
    }

    # Both columns are the primary key, and SQLAlchemy would complain about an
    # empty one in a model object before the database sees it.
    with pytest.raises(IntegrityError) as error:
        session.execute(insert(ServiceItem).values(**valid | {column: None}))
    assert error.value.orig.diag.column_name == column


# Deletions


def test_deleting_a_service_keeps_its_items(session, vehicle):
    item = save(session, new_item(vehicle))
    service = save(session, new_service(vehicle))
    other_service = save(session, new_service(vehicle))
    tick(session, service, item)
    tick(session, other_service, item)

    session.execute(delete(Service).where(Service.id == service.id))

    assert ids(session, MaintenanceItem) == {item.id}
    assert ticked(session) == {(other_service.id, item.id)}


def test_a_past_service_still_shows_an_item_the_owner_deleted(session, vehicle):
    item = save(session, new_item(vehicle, name="Wiper blades"))
    service = save(session, new_service(vehicle))
    tick(session, service, item)

    item.deleted_at = NOW
    session.flush()

    names = session.scalars(
        select(MaintenanceItem.name)
        .join(ServiceItem, ServiceItem.maintenance_item_id == MaintenanceItem.id)
        .where(ServiceItem.service_id == service.id)
    )
    assert names.all() == ["Wiper blades"]


def test_removing_the_row_of_an_item_keeps_the_service(session, vehicle):
    item = save(session, new_item(vehicle))
    other_item = save(session, new_item(vehicle, name="Brake pads"))
    service = save(session, new_service(vehicle))
    tick(session, service, item)
    tick(session, service, other_item)

    session.execute(delete(MaintenanceItem).where(MaintenanceItem.id == item.id))

    assert ids(session, Service) == {service.id}
    assert ticked(session) == {(service.id, other_item.id)}


@pytest.mark.parametrize("deleted", ["vehicle", "user"])
def test_deleting_a_vehicle_or_user_removes_items_and_services(
    session, user, vehicle, deleted
):
    other_user = save(session, new_user())
    # The vehicle that stays belongs to the same user if only a vehicle is
    # deleted, and to another user if the whole user is deleted.
    owner = user if deleted == "vehicle" else other_user
    kept_vehicle = save(session, new_vehicle(owner))
    rows = {}
    for each in (vehicle, kept_vehicle):
        item = save(session, new_item(each))
        service = save(session, new_service(each))
        tick(session, service, item)
        rows[each.id] = (item.id, service.id)
    kept_item, kept_service = rows[kept_vehicle.id]

    if deleted == "vehicle":
        session.execute(delete(Vehicle).where(Vehicle.id == vehicle.id))
    else:
        session.execute(delete(User).where(User.id == user.id))

    assert ids(session, MaintenanceItem) == {kept_item}
    assert ids(session, Service) == {kept_service}
    assert ticked(session) == {(kept_service, kept_item)}
