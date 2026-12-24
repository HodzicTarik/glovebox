"""The rules for the mileage of a vehicle."""

from datetime import date
from typing import NamedTuple

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import dates
from app.models import OdometerReading, Service, Vehicle

# After this many days without an entry, today's mileage isn't calculated.
MAX_DAYS_WITHOUT_ENTRY = 60
# The daily average needs two entries that are at least this far apart.
MIN_DAYS_FOR_AVERAGE = 14


class Entry(NamedTuple):
    """A mileage on a date, entered separately or with a service."""

    mileage: int
    date: date

    def __str__(self) -> str:
        return f"{self.mileage:,} km ({self.date})"


class VehicleMileage(NamedTuple):
    last_entry: Entry | None = None
    # Empty if it can't be calculated.
    today: int | None = None
    is_estimated: bool = False


def lock_vehicle(session: Session, vehicle: Vehicle) -> None:
    """Let other requests that lock this vehicle wait until the commit.

    Answer 404 if another request has deleted the vehicle in the meantime.
    """
    row = select(Vehicle.id).where(Vehicle.id == vehicle.id)
    if session.scalar(row.with_for_update()) is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Vehicle not found")


def get_entries(
    session: Session, vehicle: Vehicle, ignored_service: Service | None = None
) -> list[Entry]:
    readings = select(OdometerReading.mileage, OdometerReading.reading_date).where(
        OdometerReading.vehicle_id == vehicle.id
    )
    services = select(Service.mileage, Service.service_date).where(
        Service.vehicle_id == vehicle.id
    )
    if ignored_service is not None:
        services = services.where(Service.id != ignored_service.id)
    return [Entry(*row) for row in session.execute(readings.union_all(services))]


def check_mileage_fits(
    session: Session,
    vehicle: Vehicle,
    new: Entry,
    changed_service: Service | None = None,
) -> None:
    """Answer 409 if the mileage contradicts an earlier or a later date.

    Entries of the same date are not compared with each other. If a service is
    changed, its old date and mileage don't count.
    """
    # Without the lock, two requests at the same time could both pass the check
    # and contradict each other.
    lock_vehicle(session, vehicle)

    entries = get_entries(session, vehicle, ignored_service=changed_service)
    # An entry starts with its mileage, so this finds the highest and the lowest
    # one. If several are equal, it is the one with the closest date.
    lower = max((entry for entry in entries if entry.date < new.date), default=None)
    upper = min((entry for entry in entries if entry.date > new.date), default=None)

    too_low = lower is not None and new.mileage < lower.mileage
    too_high = upper is not None and new.mileage > upper.mileage
    if not too_low and not too_high:
        return
    if lower is None:
        allowed = f"at most {upper}"
    elif upper is None:
        allowed = f"at least {lower}"
    else:
        allowed = f"between {lower} and {upper}"
    raise HTTPException(status.HTTP_409_CONFLICT, f"The mileage has to be {allowed}")


def calculate_mileage(entries: list[Entry], today: date) -> VehicleMileage:
    """Return the last entry and today's mileage, estimated if possible."""
    if not entries:
        return VehicleMileage()

    # If a day has several entries, the highest one counts.
    days: dict[date, int] = {}
    for mileage, day in entries:
        days[day] = max(mileage, days.get(day, 0))
    newest = max(days)
    last_entry = Entry(days[newest], newest)

    days_since = (today - newest).days
    if days_since > MAX_DAYS_WITHOUT_ENTRY:
        return VehicleMileage(last_entry)

    oldest = min(day for day in days if day >= dates.add_months(today, -12))
    days_between = (newest - oldest).days
    if days_since == 0 or days_between < MIN_DAYS_FOR_AVERAGE:
        return VehicleMileage(last_entry, last_entry.mileage)

    daily_average = (last_entry.mileage - days[oldest]) / days_between
    estimate = round(last_entry.mileage + daily_average * days_since)
    return VehicleMileage(last_entry, estimate, is_estimated=True)
