"""The tools of the MCP server, called through the in-memory client of the SDK."""

import asyncio
import json
from datetime import UTC, datetime

import pytest
from helpers import (
    all_rows,
    login_header,
    new_item,
    new_reading,
    new_service,
    new_user,
    new_vehicle,
    save,
)
from mcp import Client
from mcp.types import CallToolResult
from sqlalchemy import create_engine, delete, select
from sqlalchemy.orm import sessionmaker

from app.config import Settings, settings
from app.mcp_server import mcp
from app.models import ServiceItem, User, Vehicle
from app.routers import vehicles
from app.seed import DEMO_EMAIL, seed

READING_TOOLS = ["list_vehicles", "get_upcoming"]


def read_answer(result: CallToolResult) -> list[dict]:
    """Return the answer of a tool that lists something."""
    assert not result.is_error, result.content
    answer = result.structured_content["result"]
    # The model reads the text, which has one block for each element.
    if answer:
        assert [json.loads(block.text) for block in result.content] == answer
    else:
        assert [block.text for block in result.content] == ["[]"]
    return answer


def read_error(result: CallToolResult, tool: str) -> str:
    """Return the sentence of an error, without what the SDK puts in front."""
    assert result.is_error
    assert result.structured_content is None
    [block] = result.content
    start = f"Error executing tool {tool}: "
    assert block.text.startswith(start)
    return block.text.removeprefix(start)


@pytest.fixture(scope="module")
def server() -> dict:
    """What a client learns when it connects."""

    async def connect() -> dict:
        async with Client(mcp, raise_exceptions=True) as client:
            tools = (await client.list_tools()).tools
            return {
                "instructions": client.instructions,
                "tools": {tool.name: tool for tool in tools},
            }

    return asyncio.run(connect())


def in_one_line(text: str) -> str:
    return " ".join(text.split())


# What a client sees


def test_the_server_has_exactly_these_tools(server):
    assert list(server["tools"]) == READING_TOOLS


@pytest.mark.parametrize("name", READING_TOOLS)
def test_the_reading_tools_have_no_inputs_and_are_marked_as_read_only(server, name):
    tool = server["tools"][name]

    assert tool.input_schema["properties"] == {}
    assert tool.annotations.read_only_hint is True


def test_the_texts_say_what_the_model_has_to_know(server):
    instructions = in_one_line(server["instructions"])
    descriptions = {
        name: in_one_line(tool.description) for name, tool in server["tools"].items()
    }

    assert "Call list_vehicles first." in instructions
    assert "isn't clear, ask the user and never guess." in instructions
    assert (
        "regular_items has every item that can be ticked in a service, also those "
        "that aren't due yet." in descriptions["list_vehicles"]
    )
    assert "say that it is an estimate" in descriptions["list_vehicles"]
    assert (
        "say that the status is based on an estimated mileage"
        in descriptions["get_upcoming"]
    )
    assert (
        "For the items in unknown, say that you can't tell if they are due, and what "
        "is missing." in descriptions["get_upcoming"]
    )


# The user


@pytest.mark.parametrize("email", ["owner@example.com", " Owner@EXAMPLE.com "])
@pytest.mark.parametrize("tool", READING_TOOLS)
def test_only_the_vehicles_of_the_user_are_in_the_answer(
    call_tool, session, monkeypatch, vehicle, tool, email
):
    save(session, new_vehicle(save(session, new_user())))
    monkeypatch.setattr(settings, "mcp_user_email", email)

    [answer] = read_answer(call_tool(tool))

    assert answer.get("vehicle", answer)["id"] == vehicle.id


@pytest.mark.parametrize("tool", READING_TOOLS)
def test_an_email_as_an_input_changes_nothing(call_tool, session, vehicle, tool):
    other = save(session, new_user())
    save(session, new_vehicle(other))

    with_email = call_tool(tool, email=other.email, mcp_user_email=other.email)

    assert read_answer(with_email) == read_answer(call_tool(tool))


@pytest.mark.parametrize(
    ("email", "sentence"),
    [
        (
            "",
            "MCP_USER_EMAIL is not set. Set it when you connect the server to "
            "Claude Code.",
        ),
        (
            "  ",
            "MCP_USER_EMAIL is not set. Set it when you connect the server to "
            "Claude Code.",
        ),
        (
            "nobody@example.com",
            "There is no Glovebox user with the email in MCP_USER_EMAIL.",
        ),
    ],
)
@pytest.mark.parametrize("tool", READING_TOOLS)
def test_without_a_known_user_every_tool_gives_an_error(
    call_tool, monkeypatch, vehicle, tool, email, sentence
):
    monkeypatch.setattr(settings, "mcp_user_email", email)

    assert read_error(call_tool(tool), tool) == sentence


def test_a_user_who_registers_later_is_found(call_tool, session, monkeypatch):
    monkeypatch.setattr(settings, "mcp_user_email", "later@example.com")
    assert call_tool("list_vehicles").is_error

    save(session, new_user(email="later@example.com"))

    assert read_answer(call_tool("list_vehicles")) == []


def test_the_api_starts_without_the_email(monkeypatch):
    monkeypatch.delenv("MCP_USER_EMAIL", raising=False)

    # Without the file, so the result doesn't depend on backend/.env.
    assert Settings(_env_file=None).mcp_user_email == ""


# list_vehicles


def test_list_vehicles_is_the_answer_of_the_api_with_the_regular_items(
    call_tool, user_client, session, user, vehicle, today
):
    save(session, new_reading(vehicle, reading_date=today, mileage=85_000))
    second = save(session, new_vehicle(user))
    never_done = save(session, new_item(vehicle, name="Tires"))
    # This one was done today, so it isn't due for a long time.
    done = save(session, new_item(vehicle, name="Brake fluid", interval_months=24))
    service = save(session, new_service(vehicle, service_date=today, mileage=85_000))
    save(session, ServiceItem(service_id=service.id, maintenance_item_id=done.id))
    save(session, new_item(vehicle, name="Insurance", kind="expiry"))
    save(session, new_item(vehicle, name="Wipers", deleted_at=datetime.now(UTC)))

    answer = read_answer(call_tool("list_vehicles"))

    assert [each.pop("regular_items") for each in answer] == [
        [
            {"id": never_done.id, "name": "Tires"},
            {"id": done.id, "name": "Brake fluid"},
        ],
        [],
    ]
    assert [each["id"] for each in answer] == [vehicle.id, second.id]
    assert answer == user_client.get("/api/vehicles").json()


@pytest.mark.parametrize("tool", READING_TOOLS)
def test_without_a_vehicle_the_list_is_empty(call_tool, tool):
    assert read_answer(call_tool(tool)) == []


# get_upcoming


def test_get_upcoming_lists_the_items_of_the_demo_cars(
    call_tool, client, session, monkeypatch, today
):
    seed(session, today, "demo password")
    monkeypatch.setattr(settings, "mcp_user_email", DEMO_EMAIL)
    user = session.scalars(select(User).where(User.email == DEMO_EMAIL)).one()
    client.headers.update(login_header(user))

    golf, yaris = answer = read_answer(call_tool("get_upcoming"))

    names = [
        {
            status: [item["name"] for item in car[status]]
            for status in ("overdue", "due_soon", "unknown")
        }
        for car in answer
    ]
    # The table in the phase 7 spec. Items that are ok or none are missing.
    assert names == [
        {
            "overdue": ["Brake fluid", "Motorway vignette"],
            "due_soon": ["Cabin filter", "Brake pads", "Registration"],
            "unknown": ["Timing belt and water pump", "Tires"],
        },
        {
            "overdue": [],
            "due_soon": ["Brake pads"],
            "unknown": [
                "Engine oil and filter",
                "Air filter",
                "Cabin filter",
                "Timing belt and water pump",
                "Tires",
                "Registration",
            ],
        },
    ]
    assert [item["name"] for item in golf["due_soon"] if item["is_estimated"]] == [
        "Brake pads"
    ]

    assert [golf["vehicle"], yaris["vehicle"]] == client.get("/api/vehicles").json()
    for car in answer:
        url = f"/api/vehicles/{car['vehicle']['id']}/items"
        from_api = {item["id"]: item for item in client.get(url).json()}
        for status in ("overdue", "due_soon", "unknown"):
            for item in car[status]:
                assert item["status"] == status
                assert item == from_api[item["id"]]


# Both


def test_reading_changes_nothing(call_tool, session, today):
    seed(session, today, "demo password")
    rows = all_rows(session)

    for tool in READING_TOOLS:
        read_answer(call_tool(tool))

    assert all_rows(session) == rows


@pytest.mark.parametrize("tool", READING_TOOLS)
def test_an_error_of_the_api_becomes_the_sentence_of_the_tool(
    call_tool, monkeypatch, vehicle, tool
):
    list_vehicles = vehicles.list_vehicles

    def list_and_delete(user, session):
        """Delete the vehicles, like another request at the same moment."""
        answer = list_vehicles(user, session)
        session.execute(delete(Vehicle))
        return answer

    monkeypatch.setattr(vehicles, "list_vehicles", list_and_delete)

    assert read_error(call_tool(tool), tool) == "Vehicle not found"


@pytest.mark.parametrize("tool", READING_TOOLS)
def test_a_database_that_does_not_answer_gives_an_error_without_details(
    call_tool, monkeypatch, caplog, tool
):
    # Nothing listens on this port, so the connection is refused right away.
    engine = create_engine(
        "postgresql+psycopg://secretuser:secretpass@127.0.0.1:1/secretdb"
    )
    monkeypatch.setattr("app.database.SessionLocal", sessionmaker(engine))

    assert (
        read_error(call_tool(tool), tool)
        == "The database doesn't answer. Check that PostgreSQL is running."
    )
    assert "127.0.0.1" in caplog.text
    assert "secretpass" not in caplog.text
