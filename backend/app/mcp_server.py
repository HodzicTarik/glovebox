"""The MCP server, which gives Claude Code tools for the service book.

Claude Code starts it with python -m app.mcp_server and talks to it over the
standard input and output. Never print anything here, because that would end up
between the messages. The log goes to the error output.

It acts for the user in MCP_USER_EMAIL and calls the functions of the API, so the
same rules apply. The model reads the docstring of every tool.
"""

import logging
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import date
from decimal import Decimal
from typing import Annotated

from fastapi import HTTPException
from fastapi.exceptions import RequestValidationError
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import AfterValidator, BaseModel, Field, ValidationError
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.auth import get_own_vehicle
from app.config import settings
from app.database import get_session
from app.mileage import lock_vehicle
from app.models import User
from app.routers import items, vehicles
from app.routers.mileage import enter_mileage, list_mileage_entries
from app.routers.services import log_service
from app.schemas import (
    EntryDate,
    Id,
    ItemResponse,
    MileageInput,
    MileageResponse,
    ServiceInput,
    ServiceResponse,
    VehicleResponse,
)

logger = logging.getLogger(__name__)

mcp = MCPServer(
    "glovebox",
    instructions="""\
Glovebox is the user's car service book. Use it to see what is due on their
vehicles, to enter a mileage and to log a service. Distances are in kilometers and
prices in EUR.

Call list_vehicles first. It has the ids of the vehicles and items that the other
tools need.

If the vehicle, the date or the mileage isn't clear, ask the user and never guess.
Everything else, such as correcting or deleting an entry, setting an interval or
renewing an insurance, is only possible in the Glovebox app.""",
)

# Tells Claude Code that a tool changes nothing.
READ_ONLY = ToolAnnotations(read_only_hint=True)
# Makes Claude Code ask the user before every call, also in auto mode.
ALWAYS_ASK = {"anthropic/requiresUserInteraction": True}

# The first date that the forms of the app accept too.
FIRST_DATE = date(1900, 1, 1)


def refuse_early_date(day: date) -> date:
    if day < FIRST_DATE:
        raise ValueError("The date can't be before 1 January 1900")
    return day


ToolDate = Annotated[EntryDate, AfterValidator(refuse_early_date)]


class ToolMileageInput(MileageInput):
    date: ToolDate


class ToolServiceInput(ServiceInput):
    date: ToolDate


VehicleId = Annotated[
    Id, Field(description="The id of the vehicle, from list_vehicles")
]


class RegularItem(BaseModel):
    id: int
    name: str


class VehicleWithItems(VehicleResponse):
    regular_items: list[RegularItem]


class UpcomingItems(BaseModel):
    vehicle: VehicleResponse
    overdue: list[ItemResponse]
    due_soon: list[ItemResponse]
    unknown: list[ItemResponse]


class SavedMileage(MileageResponse):
    # Empty if there was no entry on this date.
    replaced_mileage: int | None


def join_errors(errors: list[dict]) -> str:
    """Return the sentences with the name of the input in front, if there is one."""
    sentences = []
    for error in errors:
        sentence = error["msg"].removeprefix("Value error, ")
        # The place can also contain "body" and the position in a list.
        names = [part for part in error["loc"] if isinstance(part, str)]
        sentences.append(f"{names[-1]}: {sentence}" if names else sentence)
    return "; ".join(sentences)


def check_input[Input: BaseModel](schema: type[Input], **values: object) -> Input:
    """Check the inputs of a tool with the rules of the API."""
    try:
        return schema(**values)
    except ValidationError as error:
        raise ToolError(join_errors(error.errors())) from None


@contextmanager
def open_service_book() -> Iterator[tuple[Session, User]]:
    """Open a database session and find the user.

    An error of the API becomes a ToolError, because the model only reads the
    message of this kind.
    """
    email = settings.mcp_user_email.strip().lower()
    if not email:
        raise ToolError(
            "MCP_USER_EMAIL is not set. Set it when you connect the server to "
            "Claude Code."
        )
    try:
        with contextmanager(get_session)() as session:
            user = session.scalar(select(User).where(User.email == email))
            if user is None:
                raise ToolError(
                    "There is no Glovebox user with the email in MCP_USER_EMAIL."
                )
            yield session, user
    except HTTPException as error:
        raise ToolError(error.detail) from None
    except RequestValidationError as error:
        raise ToolError(join_errors(error.errors())) from None
    except OperationalError as error:
        # The cause can include connection details, so it only goes to the log.
        logger.error("The database doesn't answer: %s", error)
        raise ToolError(
            "The database doesn't answer. Check that PostgreSQL is running."
        ) from None


def list_vehicles_with_items(
    session: Session, user: User
) -> list[tuple[VehicleResponse, list[ItemResponse]]]:
    return [
        (
            vehicle,
            items.list_items(get_own_vehicle(vehicle.id, user, session), session),
        )
        for vehicle in vehicles.list_vehicles(user, session)
    ]


@mcp.tool(annotations=READ_ONLY)
def list_vehicles() -> list[VehicleWithItems]:
    """List the user's vehicles with their mileage and their regular maintenance items.

    Call this first, because the other tools need the ids. regular_items has every
    item that can be ticked in a service, also those that aren't due yet.

    In mileage, last_entry is the last mileage that was entered. today is the mileage
    of today. If is_estimated is true, say that it is an estimate. If today is empty,
    it can't be calculated, and the user should enter the mileage.
    """
    with open_service_book() as (session, user):
        return [
            VehicleWithItems(
                **vehicle.model_dump(),
                regular_items=[
                    RegularItem(id=item.id, name=item.name)
                    for item in vehicle_items
                    if item.kind == "regular"
                ],
            )
            for vehicle, vehicle_items in list_vehicles_with_items(session, user)
        ]


@mcp.tool(annotations=READ_ONLY)
def get_upcoming() -> list[UpcomingItems]:
    """Show what is overdue or due soon on all vehicles of the user, for example an
    oil change, the registration or the insurance.

    Every vehicle has three lists: overdue, due_soon and unknown. days_left and
    km_left are negative if an item is overdue. If km_left is empty but due_mileage
    isn't, today's mileage can't be calculated. If is_estimated is true, say that the
    status is based on an estimated mileage.

    For the items in unknown, say that you can't tell if they are due, and what is
    missing. An item of the kind expiry has no expiry date. A regular item without
    last_done_on was never done. For every other item, today's mileage can't be
    calculated, and the user should enter it.

    Items that are fine, and items without an interval that were done before, are not
    in the answer. If all three lists are empty, nothing is due.
    """
    with open_service_book() as (session, user):
        return [
            UpcomingItems(
                vehicle=vehicle,
                **{
                    status: [item for item in vehicle_items if item.status == status]
                    for status in ("overdue", "due_soon", "unknown")
                },
            )
            for vehicle, vehicle_items in list_vehicles_with_items(session, user)
        ]


@mcp.tool(meta=ALWAYS_ASK)
def add_mileage(
    vehicle_id: VehicleId,
    date: Annotated[
        date,
        Field(
            description="The date of the mileage as YYYY-MM-DD, not in the future "
            "and not before 1900-01-01"
        ),
    ],
    mileage: Annotated[int, Field(description="The mileage in kilometers")],
) -> SavedMileage:
    """Save the mileage that a vehicle had on a date.

    Use only a vehicle, a date and a mileage that the user told you. "Today" and
    "yesterday" are clear dates, and the vehicle is clear if the user has only one.
    If anything is missing or unclear, ask the user and never guess. Never save an
    estimated mileage.

    Compare the mileage with last_entry from list_vehicles. If it is much higher,
    for example because of one digit too many, ask the user first if it is right.

    Before you call this tool, tell the user in words what you will save: the
    vehicle, the date and the mileage. The permission prompt shows only ids.

    If there is already a mileage entry on that date, it is replaced.
    replaced_mileage then has the old mileage, so tell the user about it. If the
    mileage doesn't fit the other entries, nothing is saved. Tell the user why, and
    never change the number yourself.

    A service saves its own mileage, so don't call this tool for a service.
    """
    with open_service_book() as (session, user):
        data = check_input(ToolMileageInput, date=date, mileage=mileage)
        vehicle = get_own_vehicle(vehicle_id, user, session)
        # Without the lock, another request could change the old entry between
        # reading and replacing it.
        lock_vehicle(session, vehicle)
        old = {
            entry.date: entry.mileage
            for entry in list_mileage_entries(vehicle, session)
        }
        saved = enter_mileage(data, vehicle, session)
        return SavedMileage(**saved.model_dump(), replaced_mileage=old.get(data.date))


@mcp.tool(meta=ALWAYS_ASK)
def add_service(
    vehicle_id: VehicleId,
    date: Annotated[
        date,
        Field(
            description="The date of the service as YYYY-MM-DD, not in the future "
            "and not before 1900-01-01"
        ),
    ],
    mileage: Annotated[
        int, Field(description="The mileage at the service in kilometers")
    ],
    item_ids: Annotated[
        set[int],
        Field(
            description="The ids of the items that were done, from regular_items of "
            "the same vehicle"
        ),
    ] = set(),
    price: Annotated[
        Decimal | None,
        Field(
            description="The price of the whole service in EUR, only if the user "
            "said it"
        ),
    ] = None,
    note: Annotated[
        str | None,
        Field(
            description="Other work or details that the user said, at most 2,000 "
            "characters"
        ),
    ] = None,
) -> ServiceResponse:
    """Log a service that was done on a vehicle.

    Use only a vehicle, a date and a mileage that the user told you. "Today" and
    "yesterday" are clear dates, and the vehicle is clear if the user has only one.
    If anything is missing or unclear, ask the user and never guess. Never save an
    estimated mileage.

    Compare the mileage with last_entry from list_vehicles. If it is much higher,
    for example because of one digit too many, ask the user first if it is right.

    Tick only the items that the user said were done. Their ids are in regular_items
    of list_vehicles. If you aren't sure which item is meant, ask. Work that has no
    item goes into the note. Registration, insurance and other expiry items are
    never part of a service. A service needs at least one item or a note.

    Before you call this tool, tell the user in words what you will save: the
    vehicle, the date, the mileage and the names of the items, and also the price
    and the note if there are any. The permission prompt shows only ids.

    Every call logs a new service, so call this tool only once for each service. If
    it gives an error, nothing was saved. Tell the user why, and never change a
    number yourself.
    """
    with open_service_book() as (session, user):
        data = check_input(
            ToolServiceInput,
            date=date,
            mileage=mileage,
            price=price,
            note=note,
            item_ids=item_ids,
        )
        return log_service(data, get_own_vehicle(vehicle_id, user, session), session)


if __name__ == "__main__":
    mcp.run()
