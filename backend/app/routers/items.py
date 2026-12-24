from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app import dates
from app.auth import OwnVehicle
from app.database import get_session
from app.mileage import calculate_mileage, get_entries, lock_vehicle
from app.models import MaintenanceItem, Vehicle
from app.schemas import Id, ItemInput, ItemResponse
from app.status import calculate_status, get_last_done

router = APIRouter(
    prefix="/vehicles/{vehicle_id}/items",
    tags=["items"],
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "The user has no such vehicle"},
    },
)

NOT_FOUND = {404: {"description": "The user has no such vehicle or item"}}


def to_responses(
    session: Session, vehicle: Vehicle, items: list[MaintenanceItem]
) -> list[ItemResponse]:
    """Calculate the status of each item. All items belong to this vehicle."""
    today = dates.today()
    mileage = calculate_mileage(get_entries(session, vehicle), today)
    last_done = get_last_done(session, vehicle)
    return [
        ItemResponse(
            id=item.id,
            name=item.name,
            kind=item.kind,
            interval_km=item.interval_km,
            interval_months=item.interval_months,
            expiry_date=item.expiry_date,
            last_price=item.last_price,
            **calculate_status(
                item, last_done.get(item.id), mileage, today
            )._asdict(),
        )
        for item in items
    ]


def get_item(session: Session, vehicle: Vehicle, item_id: int) -> MaintenanceItem:
    item = session.scalar(
        select(MaintenanceItem).where(
            MaintenanceItem.id == item_id,
            MaintenanceItem.vehicle_id == vehicle.id,
            MaintenanceItem.deleted_at.is_(None),
        )
    )
    if item is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Item not found")
    return item


def find_deleted_item(
    session: Session, vehicle: Vehicle, data: ItemInput
) -> MaintenanceItem | None:
    """Return the deleted item with this name and kind that was deleted last."""
    return session.scalar(
        select(MaintenanceItem)
        .where(
            MaintenanceItem.vehicle_id == vehicle.id,
            func.lower(MaintenanceItem.name) == func.lower(data.name),
            MaintenanceItem.kind == data.kind,
            MaintenanceItem.deleted_at.is_not(None),
        )
        .order_by(MaintenanceItem.deleted_at.desc(), MaintenanceItem.id.desc())
        .limit(1)
    )


def save_item(
    session: Session, vehicle: Vehicle, item: MaintenanceItem, data: ItemInput
) -> ItemResponse:
    for field, value in data:
        setattr(item, field, value)
    session.add(item)
    try:
        # The database checks that no other current item has this name.
        session.flush()
    except IntegrityError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This vehicle already has an item with this name"
        ) from None
    # Right after the commit, another request could delete the vehicle. The
    # refresh reads the price as it was saved, with two decimals.
    session.refresh(item)
    response = to_responses(session, vehicle, [item])[0]
    session.commit()
    return response


@router.get("")
def list_items(
    vehicle: OwnVehicle, session: Annotated[Session, Depends(get_session)]
) -> list[ItemResponse]:
    items = session.scalars(
        select(MaintenanceItem)
        .where(
            MaintenanceItem.vehicle_id == vehicle.id,
            MaintenanceItem.deleted_at.is_(None),
        )
        .order_by(MaintenanceItem.id)
    )
    return to_responses(session, vehicle, items.all())


@router.post(
    "",
    status_code=status.HTTP_201_CREATED,
    responses={409: {"description": "Another item has this name"}},
)
def add_item(
    data: ItemInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> ItemResponse:
    """Add an item. A deleted item with this name and kind comes back instead."""
    lock_vehicle(session, vehicle)
    item = find_deleted_item(session, vehicle, data)
    if item is None:
        item = MaintenanceItem(vehicle_id=vehicle.id)
    item.deleted_at = None
    return save_item(session, vehicle, item, data)


@router.put(
    "/{item_id}",
    responses=NOT_FOUND
    | {409: {"description": "Another item has this name, or the kind is different"}},
)
def change_item(
    item_id: Id,
    data: ItemInput,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> ItemResponse:
    lock_vehicle(session, vehicle)
    item = get_item(session, vehicle, item_id)
    if data.kind != item.kind:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "The kind of an item can't be changed"
        )
    return save_item(session, vehicle, item, data)


@router.delete(
    "/{item_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND
)
def delete_item(
    item_id: Id,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> None:
    """Hide an item. Its row stays, because past services still show it."""
    lock_vehicle(session, vehicle)
    item = get_item(session, vehicle, item_id)
    item.deleted_at = datetime.now(UTC)
    session.commit()
