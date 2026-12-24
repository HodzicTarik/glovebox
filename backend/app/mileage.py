"""The rules for the mileage of a vehicle."""

from datetime import date
from typing import NamedTuple

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import OdometerReading, Service, Vehicle


class Entry(NamedTuple):
    """A mileage on a date, entered separately or with a service."""

    mileage: int
    date: date

    def __str__(self) -> str:
        return f"{self.mileage:,} km ({self.date})"


def get_entries(session: Session, vehicle: Vehicle) -> list[Entry]:
    readings = select(OdometerReading.mileage, OdometerReading.reading_date).where(
        OdometerReading.vehicle_id == vehicle.id
    )
    services = select(Service.mileage, Service.service_date).where(
        Service.vehicle_id == vehicle.id
    )
    return [Entry(*row) for row in session.execute(readings.union_all(services))]


def check_mileage_fits(session: Session, vehicle: Vehicle, new: Entry) -> None:
    """Answer 409 if the mileage contradicts an earlier or a later date.

    Entries of the same date are not compared with each other.
    """
    # Until the commit, a second request for this vehicle waits here. Otherwise
    # both could pass the check and contradict each other.
    row = select(Vehicle.id).where(Vehicle.id == vehicle.id)
    session.execute(row.with_for_update())

    entries = get_entries(session, vehicle)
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
