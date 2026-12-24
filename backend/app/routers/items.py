from datetime import UTC, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.auth import OwnVehicle
from app.database import get_session
from app.models import MaintenanceItem, Vehicle
from app.schemas import Id, ItemInput, ItemResponse

router = APIRouter(
    prefix="/vehicles/{vehicle_id}/items",
    tags=["items"],
    responses={
        401: {"description": "Not logged in"},
        404: {"description": "The user has no such vehicle"},
    },
)

NOT_FOUND = {404: {"description": "The user has no such vehicle or item"}}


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


def save_item(session: Session, item: MaintenanceItem, data: ItemInput) -> ItemResponse:
    for field, value in data:
        setattr(item, field, value)
    session.add(item)
    try:
        # The database checks that no other current item has this name.
        session.commit()
    except IntegrityError:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "This vehicle already has an item with this name"
        ) from None
    return ItemResponse.model_validate(item)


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
    return [ItemResponse.model_validate(item) for item in items]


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
    item = find_deleted_item(session, vehicle, data)
    if item is None:
        item = MaintenanceItem(vehicle_id=vehicle.id)
    item.deleted_at = None
    return save_item(session, item, data)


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
    item = get_item(session, vehicle, item_id)
    if data.kind != item.kind:
        raise HTTPException(
            status.HTTP_409_CONFLICT, "The kind of an item can't be changed"
        )
    return save_item(session, item, data)


@router.delete(
    "/{item_id}", status_code=status.HTTP_204_NO_CONTENT, responses=NOT_FOUND
)
def delete_item(
    item_id: Id,
    vehicle: OwnVehicle,
    session: Annotated[Session, Depends(get_session)],
) -> None:
    """Hide an item. Its row stays, because past services still show it."""
    item = get_item(session, vehicle, item_id)
    item.deleted_at = datetime.now(UTC)
    session.commit()
