"""The endpoints that only n8n calls: who gets an email, and what was sent."""

from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy.orm import Session

from app import dates
from app.auth import check_n8n_key
from app.database import get_session
from app.emails import VehicleReminders, write_reminder
from app.mileage import calculate_mileage, get_entries
from app.models import MaintenanceItem, SentReminder, User, Vehicle
from app.routers.items import list_items
from app.schemas import (
    ItemResponse,
    Reminder,
    ReminderEmailResponse,
    SentRemindersInput,
)

router = APIRouter(
    prefix="/n8n",
    tags=["n8n"],
    dependencies=[Depends(check_n8n_key)],
    responses={401: {"description": "The key is missing or wrong"}},
)

# Nobody can receive an email there. The registration refuses other reserved
# names, but not these.
EXAMPLE_DOMAINS = (".example.com", ".example.org", ".example.net", ".example")


def is_example_address(email: str) -> bool:
    domain = email.rpartition("@")[2]
    # With a dot in front, subdomains match too, but myexample.com doesn't.
    return f".{domain}".endswith(EXAMPLE_DOMAINS)


def to_reminder(item: ItemResponse) -> Reminder:
    return Reminder(
        item_id=item.id,
        stage=item.status,
        due_date=item.due_date,
        due_mileage=item.due_mileage,
    )


def get_new_items(session: Session, vehicle: Vehicle) -> list[ItemResponse]:
    """Return the items that need a reminder, with the overdue ones first."""
    rows = session.execute(
        select(
            SentReminder.maintenance_item_id,
            SentReminder.stage,
            SentReminder.due_date,
            SentReminder.due_mileage,
        )
        .join(MaintenanceItem)
        .where(MaintenanceItem.vehicle_id == vehicle.id)
    )
    sent = {tuple(row) for row in rows}
    items = [
        item
        for item in list_items(vehicle, session)
        if item.status in ("overdue", "due_soon")
        and (item.id, item.status, item.due_date, item.due_mileage) not in sent
    ]
    # Items with the same status keep their order.
    return sorted(items, key=lambda item: item.status != "overdue")


@router.get("/reminders")
def list_reminders(
    session: Annotated[Session, Depends(get_session)],
) -> list[ReminderEmailResponse]:
    """List one email for each owner with something new. Nothing is saved."""
    emails = []
    for user in session.scalars(select(User).order_by(User.id)).all():
        if is_example_address(user.email):
            continue
        vehicles = []
        for vehicle in session.scalars(
            select(Vehicle).where(Vehicle.user_id == user.id).order_by(Vehicle.id)
        ).all():
            if items := get_new_items(session, vehicle):
                mileage = calculate_mileage(
                    get_entries(session, vehicle), dates.today()
                )
                vehicles.append(VehicleReminders(vehicle, mileage, items))
        if vehicles:
            emails.append(
                ReminderEmailResponse(
                    to=user.email,
                    **write_reminder(vehicles)._asdict(),
                    reminders=[
                        to_reminder(item) for each in vehicles for item in each.items
                    ],
                )
            )
    return emails


@router.post("/reminders/sent", status_code=status.HTTP_204_NO_CONTENT)
def save_sent_reminders(
    data: SentRemindersInput, session: Annotated[Session, Depends(get_session)]
) -> None:
    """Save what the emails said. The same call can be sent twice."""
    # An item can be gone, together with its vehicle. The others can't be removed
    # until the commit.
    existing = set(
        session.scalars(
            select(MaintenanceItem.id)
            .where(MaintenanceItem.id.in_({each.item_id for each in data.reminders}))
            .with_for_update(read=True, key_share=True)
        )
    )
    rows = [
        {
            "maintenance_item_id": each.item_id,
            "stage": each.stage,
            "due_date": each.due_date,
            "due_mileage": each.due_mileage,
        }
        for each in data.reminders
        if each.item_id in existing
    ]
    if rows:
        session.execute(insert(SentReminder).values(rows).on_conflict_do_nothing())
    session.commit()
