from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import OwnVehicle
from app.database import get_session
from app.mileage import Entry, check_mileage_fits, lock_vehicle
from app.models import OdometerReading
from app.schemas import Id, MileageInput, MileageResponse

router = APIRouter(
    prefix="/vehicles/{vehicle_id}/mileage",
    tags=["mileage"],
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "The user has no such vehicle"},
    },
)


def to_response(reading: OdometerReading) -> MileageResponse:
    return MileageResponse(
        id=reading.id, date=reading.reading_date, mileage=reading.mileage
    )


@router.get("")
def list_mileage_entries(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> list[MileageResponse]:
    """List what the owner entered separately, without the services."""
    readings = session.scalars(
        select(OdometerReading)
        .where(OdometerReading.vehicle_id == vehicle.id)
        .order_by(OdometerReading.reading_date.desc())
    )
    return [to_response(reading) for reading in readings]


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "The mileage doesn't fit the other entries"}},
)
def enter_mileage(
    data: MileageInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> MileageResponse:
    """Save an entry. It replaces the entry of the same date, if there is one."""
    check_mileage_fits(session, vehicle, Entry(data.mileage, data.date))
    reading = session.scalar(
        select(OdometerReading).where(
            OdometerReading.vehicle_id == vehicle.id,
            OdometerReading.reading_date == data.date,
        )
    )
    if reading is None:
        reading = OdometerReading(vehicle_id=vehicle.id, reading_date=data.date)
        session.add(reading)
    reading.mileage = data.mileage
    session.flush()
    # Right after the commit, another request could delete the entry.
    response = to_response(reading)
    session.commit()
    return response


@router.delete(
    "/{entry_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    responses={404: {"description": "The user has no such vehicle or entry"}},
)
def delete_mileage_entry(
    entry_id: Id,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> None:
    lock_vehicle(session, vehicle)
    reading = session.scalar(
        select(OdometerReading).where(
            OdometerReading.id == entry_id, OdometerReading.vehicle_id == vehicle.id
        )
    )
    if reading is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Mileage entry not found")
    session.delete(reading)
    session.commit()
