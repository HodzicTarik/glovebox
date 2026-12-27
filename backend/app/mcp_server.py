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

from fastapi import HTTPException
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import ToolAnnotations
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from app.auth import get_own_vehicle
from app.config import settings
from app.database import get_session
from app.models import User
from app.routers import items, vehicles
from app.schemas import ItemResponse, VehicleResponse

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


if __name__ == "__main__":
    mcp.run()
