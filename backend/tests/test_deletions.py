from helpers import DAY, ids, new_item, new_service, new_user, new_vehicle, save
from sqlalchemy import delete, func, select

from app.models import (
    Base,
    Manual,
    ManualPage,
    OdometerReading,
    SentReminder,
    ServiceItem,
    User,
    Vehicle,
)

OTHER_TABLES = set(Base.metadata.tables) - {"users"}


def new_full_vehicle(session, user: User) -> Vehicle:
    """Save a vehicle with one row in every table that belongs to vehicles."""
    vehicle = save(session, new_vehicle(user))
    save(
        session,
        OdometerReading(vehicle_id=vehicle.id, reading_date=DAY, mileage=50_000),
    )
    item = save(session, new_item(vehicle))
    service = save(session, new_service(vehicle))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item.id))
    save(
        session,
        SentReminder(maintenance_item_id=item.id, stage="overdue", due_date=DAY),
    )
    manual = save(
        session, Manual(vehicle_id=vehicle.id, file_name="manual.pdf", language="en")
    )
    save(
        session,
        ManualPage(
            manual_id=manual.id,
            page_number=1,
            content="Tires",
            search_vector=func.to_tsvector("english", "Tires"),
        ),
    )
    return vehicle


def row_counts(session) -> dict[str, int]:
    return {
        name: session.scalar(select(func.count()).select_from(table))
        for name, table in Base.metadata.tables.items()
    }


# One row per table stays in both tests. It can only belong to the vehicle that
# was kept, because a foreign key can't point to a deleted row.


def test_deleting_a_vehicle_empties_its_rows_in_every_table(session, user):
    vehicle = new_full_vehicle(session, user)
    kept_vehicle = new_full_vehicle(session, user)
    assert row_counts(session) == {"users": 1} | dict.fromkeys(OTHER_TABLES, 2)

    session.execute(delete(Vehicle).where(Vehicle.id == vehicle.id))

    assert ids(session, Vehicle) == {kept_vehicle.id}
    assert row_counts(session) == {"users": 1} | dict.fromkeys(OTHER_TABLES, 1)


def test_deleting_a_user_empties_their_rows_in_every_table(session, user):
    other_user = save(session, new_user())
    new_full_vehicle(session, user)
    kept_vehicle = new_full_vehicle(session, other_user)
    assert row_counts(session) == {"users": 2} | dict.fromkeys(OTHER_TABLES, 2)

    session.execute(delete(User).where(User.id == user.id))

    assert ids(session, User) == {other_user.id}
    assert ids(session, Vehicle) == {kept_vehicle.id}
    assert row_counts(session) == {"users": 1} | dict.fromkeys(OTHER_TABLES, 1)
