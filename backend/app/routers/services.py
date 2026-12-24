from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.exceptions import RequestValidationError
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.auth import OwnVehicle
from app.database import get_session
from app.mileage import Entry, check_mileage_fits, lock_vehicle
from app.models import MaintenanceItem, Service, ServiceItem, Vehicle
from app.schemas import Id, ServiceInput, ServiceItemResponse, ServiceResponse

router = APIRouter(
    prefix="/vehicles/{vehicle_id}/services",
    tags=["services"],
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "The user has no such vehicle"},
    },
)

NOT_FOUND = {404: {"description": "The user has no such vehicle or service"}}
DOES_NOT_FIT = {409: {"description": "The mileage doesn't fit the other entries"}}


def to_responses(
    session: Session, vehicle: Vehicle, services: list[Service]
) -> list[ServiceResponse]:
    """Add the items to each service. All services belong to this vehicle."""
    items: dict[int, list[ServiceItemResponse]] = defaultdict(list)
    rows = session.execute(
        select(ServiceItem.service_id, MaintenanceItem)
        .join(MaintenanceItem, MaintenanceItem.id == ServiceItem.maintenance_item_id)
        .where(MaintenanceItem.vehicle_id == vehicle.id)
        .order_by(MaintenanceItem.id)
    )
    for service_id, item in rows:
        items[service_id].append(
            ServiceItemResponse(
                id=item.id, name=item.name, is_deleted=item.deleted_at is not None
            )
        )
    return [
        ServiceResponse(
            id=service.id,
            date=service.service_date,
            mileage=service.mileage,
            price=service.price,
            note=service.note,
            items=items[service.id],
        )
        for service in services
    ]


def get_service(session: Session, vehicle: Vehicle, service_id: int) -> Service:
    """Return the service, or answer 404. Nobody else can change it meanwhile."""
    # Without the lock, another request could delete the service before this one
    # saves it.
    lock_vehicle(session, vehicle)
    service = session.scalar(
        select(Service).where(
            Service.id == service_id, Service.vehicle_id == vehicle.id
        )
    )
    if service is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Service not found")
    return service


def check_items(
    session: Session,
    vehicle: Vehicle,
    item_ids: set[int],
    changed_service: Service | None = None,
) -> None:
    """Answer 422 if one of the items can't be ticked.

    The answer is always the same, so nobody learns whether someone else's item
    exists.
    """
    allowed = set(
        session.scalars(
            select(MaintenanceItem.id).where(
                MaintenanceItem.vehicle_id == vehicle.id,
                MaintenanceItem.kind == "regular",
                MaintenanceItem.deleted_at.is_(None),
            )
        )
    )
    if changed_service is not None:
        # An item that was deleted later can stay in this service.
        allowed.update(
            session.scalars(
                select(ServiceItem.maintenance_item_id).where(
                    ServiceItem.service_id == changed_service.id
                )
            )
        )
    if not item_ids.issubset(allowed):
        raise RequestValidationError(
            [
                {
                    "type": "value_error",
                    "loc": ("body", "item_ids"),
                    "msg": "Only current regular items of this vehicle can be ticked",
                }
            ]
        )


def save_service(
    session: Session, vehicle: Vehicle, service: Service, data: ServiceInput
) -> ServiceResponse:
    """Save a new or a changed service with exactly the ticked items."""
    service.service_date = data.date
    service.mileage = data.mileage
    service.price = data.price
    service.note = data.note
    session.add(service)
    # The ticked items need the id of the service.
    session.flush()
    session.execute(delete(ServiceItem).where(ServiceItem.service_id == service.id))
    session.add_all(
        ServiceItem(service_id=service.id, maintenance_item_id=item_id)
        for item_id in data.item_ids
    )
    session.flush()
    # The response is built before the commit, because another request could
    # delete the service right after it. The refresh reads the price as it was
    # saved, with two decimals.
    session.refresh(service)
    response = to_responses(session, vehicle, [service])[0]
    session.commit()
    return response


@router.get("")
def list_services(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> list[ServiceResponse]:
    services = session.scalars(
        select(Service)
        .where(Service.vehicle_id == vehicle.id)
        .order_by(
            Service.service_date.desc(), Service.mileage.desc(), Service.id.desc()
        )
    )
    return to_responses(session, vehicle, services.all())


@router.post("", status_code=status.HTTP_201_CREATED, responses=DOES_NOT_FIT)
def log_service(
    data: ServiceInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> ServiceResponse:
    check_items(session, vehicle, data.item_ids)
    check_mileage_fits(session, vehicle, Entry(data.mileage, data.date))
    return save_service(session, vehicle, Service(vehicle_id=vehicle.id), data)


@router.put("/{service_id}", responses=NOT_FOUND | DOES_NOT_FIT)
def change_service(
    service_id: Id,
    data: ServiceInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> ServiceResponse:
    service = get_service(session, vehicle, service_id)
    check_items(session, vehicle, data.item_ids, service)
    check_mileage_fits(session, vehicle, Entry(data.mileage, data.date), service)
    return save_service(session, vehicle, service, data)


@router.delete(
    "/{service_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND
)
def delete_service(
    service_id: Id,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> None:
    service = get_service(session, vehicle, service_id)
    # The database also removes the ticks. The items themselves stay.
    session.delete(service)
    session.commit()
