"""The status of a maintenance item. It is always calculated and never saved."""

from datetime import date
from typing import NamedTuple

from sqlalchemy import select
from sqlalchemy.orm import Session

from app import dates
from app.mileage import Entry, VehicleMileage
from app.models import MaintenanceItem, Service, ServiceItem, Vehicle

DUE_SOON_DAYS = 30
DUE_SOON_KM = 1_000


class ItemStatus(NamedTuple):
    status: str
    is_estimated: bool
    last_done_on: date | None
    last_done_mileage: int | None
    due_date: date | None
    due_mileage: int | None
    days_left: int | None
    km_left: int | None


def get_last_done(session: Session, vehicle: Vehicle) -> dict[int, Entry]:
    """Return the latest service of every item that was ever done, by item id."""
    rows = session.execute(
        select(ServiceItem.maintenance_item_id, Service.mileage, Service.service_date)
        .join(Service, Service.id == ServiceItem.service_id)
        .where(Service.vehicle_id == vehicle.id)
        .order_by(Service.service_date, Service.mileage)
    )
    # A later row replaces an earlier one, so the latest service stays. On the
    # same day, it is the one with the higher mileage.
    return {item_id: Entry(mileage, day) for item_id, mileage, day in rows}


def rate(left: int | None, due_soon: int) -> str | None:
    """Return the status for the days or kilometers that are left."""
    if left is None:
        return None
    if left < 0:
        return "overdue"
    return "due_soon" if left <= due_soon else "ok"


def calculate_status(
    item: MaintenanceItem,
    last_done: Entry | None,
    mileage: VehicleMileage,
    today: date,
) -> ItemStatus:
    # An expiry item has no interval, and a regular item has no expiry date.
    due_date = item.expiry_date
    due_mileage = None
    if last_done and item.interval_months:
        due_date = dates.add_months(last_done.date, item.interval_months)
    if last_done and item.interval_km:
        due_mileage = last_done.mileage + item.interval_km

    days_left = (due_date - today).days if due_date else None
    by_date = rate(days_left, DUE_SOON_DAYS)

    km_left = None
    by_mileage = None
    if due_mileage is not None and mileage.today is not None:
        km_left = due_mileage - mileage.today
        by_mileage = rate(km_left, DUE_SOON_KM)
    elif due_mileage is not None:
        # Today's mileage can't be calculated. The last entry can still show that
        # the item is due, but not that it is fine.
        by_mileage = rate(due_mileage - mileage.last_entry.mileage, DUE_SOON_KM)
        if by_mileage == "ok":
            by_mileage = "unknown"

    if last_done and not item.interval_km and not item.interval_months:
        status = "none"
    else:
        # The first one that matches decides. If there is neither a date nor a
        # mileage, the item was never done or has no expiry date.
        status = next(
            (
                each
                for each in ("overdue", "due_soon", "unknown", "ok")
                if each in (by_date, by_mileage)
            ),
            "unknown",
        )

    return ItemStatus(
        status=status,
        # Only if the kilometers alone lead to this status.
        is_estimated=mileage.is_estimated and by_mileage == status,
        last_done_on=last_done.date if last_done else None,
        last_done_mileage=last_done.mileage if last_done else None,
        due_date=due_date,
        due_mileage=due_mileage,
        days_left=days_left,
        km_left=km_left,
    )
