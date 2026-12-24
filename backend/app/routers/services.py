from collections import defaultdict
from typing import Annotated

from fastapi import APIRouter, Depends, status
from fastapi.exceptions import RequestValidationError
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import OwnVehicle
from app.database import get_session
from app.mileage import Entry, check_mileage_fits
from app.models import MaintenanceItem, Service, ServiceItem, Vehicle
from app.schemas import ServiceInput, ServiceItemResponse, ServiceResponse

router = APIRouter(
    prefix="/vehicles/{vehicle_id}/services",
    tags=["services"],
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "The user has no such vehicle"},
    },
)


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


def check_items(session: Session, vehicle: Vehicle, item_ids: set[int]) -> None:
    """Answer 422 if one of the items can't be ticked.

    The answer is always the same, so nobody learns whether someone else's item
    exists.
    """
    allowed = session.scalars(
        select(MaintenanceItem.id).where(
            MaintenanceItem.vehicle_id == vehicle.id,
            MaintenanceItem.kind == "regular",
            MaintenanceItem.deleted_at.is_(None),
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


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "The mileage doesn't fit the other entries"}},
)
def log_service(
    data: ServiceInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> ServiceResponse:
    check_items(session, vehicle, data.item_ids)
    check_mileage_fits(session, vehicle, Entry(data.mileage, data.date))
    service = Service(
        vehicle_id=vehicle.id,
        service_date=data.date,
        mileage=data.mileage,
        price=data.price,
        note=data.note,
    )
    session.add(service)
    # The ticked items need the id of the service.
    session.flush()
    session.add_all(
        ServiceItem(service_id=service.id, maintenance_item_id=item_id)
        for item_id in data.item_ids
    )
    session.commit()
    return to_responses(session, vehicle, [service])[0]
