from datetime import timedelta

import pytest
from helpers import DAY, MISSING_ID, ids, new_item, new_service, save
from sqlalchemy import delete, func, null, select

from app.models import MaintenanceItem, SentReminder, Service, ServiceItem


@pytest.fixture
def item(session, vehicle) -> MaintenanceItem:
    return save(session, new_item(vehicle))


def new_reminder(item: MaintenanceItem, **changes) -> SentReminder:
    values = {
        "maintenance_item_id": item.id,
        "stage": "due_soon",
        "due_date": DAY,
        "due_mileage": 65_000,
    }
    return SentReminder(**values | changes)


@pytest.mark.parametrize("stage", ["due soon", "ok", ""])
def test_an_unknown_stage_is_refused(item, assert_refused, stage):
    assert_refused(new_reminder(item, stage=stage), "ck_sent_reminders_stage_known")


def test_a_reminder_needs_a_due_date_or_a_due_mileage(item, assert_refused):
    assert_refused(
        new_reminder(item, due_date=None, due_mileage=None),
        "ck_sent_reminders_due_filled",
    )


@pytest.mark.parametrize(
    "due",
    [
        {"due_date": DAY, "due_mileage": 65_000},
        {"due_date": DAY, "due_mileage": None},
        {"due_date": None, "due_mileage": 65_000},
    ],
)
def test_the_same_reminder_is_saved_only_once(session, item, assert_refused, due):
    save(session, new_reminder(item, **due))

    assert_refused(new_reminder(item, **due), "uq_sent_reminders_once")


@pytest.mark.parametrize(
    "change",
    [
        {"stage": "overdue"},
        {"due_date": DAY + timedelta(days=365)},
        {"due_date": None},
        {"due_mileage": 80_000},
        {"due_mileage": None},
    ],
)
def test_a_new_stage_or_due_value_allows_a_new_reminder(session, item, change):
    save(session, new_reminder(item))
    save(session, new_reminder(item, **change))


def test_two_items_can_get_the_same_reminder(session, vehicle, item):
    other_item = save(session, new_item(vehicle, name="Brake pads"))

    save(session, new_reminder(item))
    save(session, new_reminder(other_item))


def test_the_time_of_sending_is_filled_automatically(session, item):
    reminder = save(session, new_reminder(item))

    # now() stays the same within a transaction.
    assert reminder.sent_at == session.scalar(select(func.now()))


@pytest.mark.parametrize("column", ["maintenance_item_id", "stage", "sent_at"])
def test_required_reminder_columns(item, assert_refused, column):
    # null() instead of None, because None would use the default of sent_at.
    assert_refused(new_reminder(item, **{column: null()}), column)


def test_a_reminder_needs_an_existing_item(item, assert_refused):
    assert_refused(
        new_reminder(item, maintenance_item_id=MISSING_ID),
        "fk_sent_reminders_maintenance_item_id_maintenance_items",
    )


def test_removing_the_row_of_an_item_removes_its_reminders(session, vehicle, item):
    other_item = save(session, new_item(vehicle, name="Brake pads"))
    service = save(session, new_service(vehicle))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=item.id))
    save(session, new_reminder(item))
    other_reminder = save(session, new_reminder(other_item))

    session.execute(delete(MaintenanceItem).where(MaintenanceItem.id == item.id))

    assert ids(session, SentReminder) == {other_reminder.id}
    assert ids(session, Service) == {service.id}
