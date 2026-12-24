from typing import Annotated

from fastapi import APIRouter, Depends, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import dates
from app.auth import CurrentUser, OwnVehicle
from app.database import get_session
from app.default_items import DEFAULT_ITEMS
from app.mileage import calculate_mileage, get_entries, lock_vehicle
from app.models import MaintenanceItem, Vehicle
from app.schemas import VehicleInput, VehicleMileageResponse, VehicleResponse

router = APIRouter(
    prefix="/vehicles",
    tags=["vehicles"],
    responses={401: {"description": "Not logged in"}},
)

NOT_FOUND = {404: {"description": "The user has no such vehicle"}}


def to_response(session: Session, vehicle: Vehicle) -> VehicleResponse:
    mileage = calculate_mileage(get_entries(session, vehicle), dates.today())
    return VehicleResponse(
        id=vehicle.id,
        make=vehicle.make,
        model=vehicle.model,
        year=vehicle.year,
        fuel_type=vehicle.fuel_type,
        license_plate=vehicle.license_plate,
        mileage=VehicleMileageResponse.model_validate(mileage),
    )


@router.get("")
def list_vehicles(
    user: CurrentUser, session: Annotated[Session, Depends(get_session)]
) -> list[VehicleResponse]:
    vehicles = session.scalars(
        select(Vehicle).where(Vehicle.user_id == user.id).order_by(Vehicle.id)
    )
    return [to_response(session, vehicle) for vehicle in vehicles]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_vehicle(
    data: VehicleInput,
    user: CurrentUser,
    session: Annotated[Session, Depends(get_session)],
) -> VehicleResponse:
    vehicle = Vehicle(user_id=user.id, **data.model_dump())
    session.add(vehicle)
    # The items need the id of the vehicle.
    session.flush()
    session.add_all(
        MaintenanceItem(vehicle_id=vehicle.id, name=name, kind=kind)
        for name, kind in DEFAULT_ITEMS
    )
    session.commit()
    return to_response(session, vehicle)


@router.get("/{vehicle_id}", responses=NOT_FOUND)
def get_vehicle(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> VehicleResponse:
    return to_response(session, vehicle)


@router.put("/{vehicle_id}", responses=NOT_FOUND)
def change_vehicle(
    data: VehicleInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> VehicleResponse:
    lock_vehicle(session, vehicle)
    for field, value in data:
        setattr(vehicle, field, value)
    # Right after the commit, another request could delete the vehicle.
    response = to_response(session, vehicle)
    session.commit()
    return response


@router.delete(
    "/{vehicle_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND
)
def delete_vehicle(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> None:
    # The database deletes everything that belongs to the vehicle.
    session.delete(vehicle)
    session.commit()
