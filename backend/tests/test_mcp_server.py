"""The tools of the MCP server, called through the in-memory client of the SDK."""

import asyncio
import json
from datetime import UTC, date, datetime

import pytest
from helpers import (
    MISSING_ID,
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
from sqlalchemy import create_engine, delete, select, update
from sqlalchemy.orm import sessionmaker

from app.config import Settings, settings
from app.mcp_server import mcp
from app.mileage import lock_vehicle
from app.models import OdometerReading, ServiceItem, User, Vehicle
from app.routers import vehicles
from app.seed import DEMO_EMAIL, seed

READING_TOOLS = ["list_vehicles", "get_upcoming"]
WRITING_TOOLS = ["add_mileage", "add_service"]

DAY_BEFORE = date(2026, 12, 23)
# Stands for an input that isn't sent at all.
MISSING = object()


def get_inputs(tool: str, vehicle_id: int = 1, **changes) -> dict:
    """Return the shortest inputs that a tool accepts, with some of them changed."""
    if tool in READING_TOOLS:
        return {}
    inputs = {"vehicle_id": vehicle_id, "date": "2026-12-24", "mileage": 85_000}
    if tool == "add_service":
        inputs["note"] = "New door lock"
    return inputs | changes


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


def read_saved(result: CallToolResult) -> dict:
    """Return the answer of a tool that saves something."""
    assert not result.is_error, result.content
    [block] = result.content
    assert json.loads(block.text) == result.structured_content
    return result.structured_content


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
    assert list(server["tools"]) == READING_TOOLS + WRITING_TOOLS


@pytest.mark.parametrize("name", READING_TOOLS)
def test_the_reading_tools_have_no_inputs_and_are_marked_as_read_only(server, name):
    tool = server["tools"][name]

    assert tool.input_schema["properties"] == {}
    assert tool.annotations.read_only_hint is True


@pytest.mark.parametrize(
    ("name", "optional"),
    [("add_mileage", set()), ("add_service", {"item_ids", "price", "note"})],
)
def test_the_writing_tools_have_exactly_these_inputs(server, name, optional):
    schema = server["tools"][name].input_schema
    required = {"vehicle_id", "date", "mileage"}

    assert schema["properties"].keys() == required | optional
    assert set(schema["required"]) == required
    assert all(each["description"] for each in schema["properties"].values())


def test_claude_code_always_asks_before_the_writing_tools_and_only_there(server):
    marks = {name: tool.meta for name, tool in server["tools"].items()}

    # Claude Code ignores every other value than true.
    always_ask = {"anthropic/requiresUserInteraction": True}
    assert marks == {
        "list_vehicles": None,
        "get_upcoming": None,
        "add_mileage": always_ask,
        "add_service": always_ask,
    }


@pytest.mark.parametrize("name", WRITING_TOOLS)
def test_the_writing_tools_say_when_to_ask_and_what_to_tell(server, name):
    description = in_one_line(server["tools"][name].description)

    for sentence in (
        "If anything is missing or unclear, ask the user and never guess.",
        "Never save an estimated mileage.",
        "If it is much higher, for example because of one digit too many, ask the "
        "user first if it is right.",
        "Before you call this tool, tell the user in words what you will save: the "
        "vehicle, the date",
    ):
        assert sentence in description
    if name == "add_service":
        assert "the mileage and the names of the items" in description
    else:
        assert "it is replaced. replaced_mileage then has the old" in description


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


@pytest.mark.usefixtures("today")
@pytest.mark.parametrize("tool", WRITING_TOOLS)
@pytest.mark.parametrize("exists", [True, False], ids=["someone else's", "missing"])
def test_nothing_is_saved_for_a_vehicle_the_user_does_not_have(
    call_tool, session, tool, exists
):
    other = save(session, new_user())
    vehicle_id = save(session, new_vehicle(other)).id if exists else MISSING_ID
    rows = all_rows(session)

    # The email of the owner doesn't help.
    result = call_tool(tool, **get_inputs(tool, vehicle_id), email=other.email)

    assert read_error(result, tool) == "Vehicle not found"
    assert all_rows(session) == rows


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
@pytest.mark.usefixtures("today")
@pytest.mark.parametrize("tool", READING_TOOLS + WRITING_TOOLS)
def test_without_a_known_user_every_tool_gives_an_error(
    call_tool, session, monkeypatch, vehicle, tool, email, sentence
):
    monkeypatch.setattr(settings, "mcp_user_email", email)
    rows = all_rows(session)

    result = call_tool(tool, **get_inputs(tool, vehicle.id))

    assert read_error(result, tool) == sentence
    assert all_rows(session) == rows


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


# Both reading tools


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


# Every tool


@pytest.mark.parametrize("tool", READING_TOOLS + WRITING_TOOLS)
def test_a_database_that_does_not_answer_gives_an_error_without_details(
    call_tool, monkeypatch, caplog, tool
):
    # Nothing listens on this port, so the connection is refused right away.
    engine = create_engine(
        "postgresql+psycopg://secretuser:secretpass@127.0.0.1:1/secretdb"
    )
    monkeypatch.setattr("app.database.SessionLocal", sessionmaker(engine))

    assert (
        read_error(call_tool(tool, **get_inputs(tool)), tool)
        == "The database doesn't answer. Check that PostgreSQL is running."
    )
    assert "127.0.0.1" in caplog.text
    assert "secretpass" not in caplog.text


# add_mileage


def test_a_mileage_is_saved_like_by_the_api(
    call_tool, user_client, session, user, vehicle, today
):
    second = save(session, new_vehicle(user))
    values = {"date": "2026-12-20", "mileage": 85_000}

    saved = read_saved(call_tool("add_mileage", vehicle_id=vehicle.id, **values))
    by_api = user_client.post(f"/api/vehicles/{second.id}/mileage", json=values).json()

    assert saved.pop("replaced_mileage") is None
    assert saved == by_api | {"id": saved["id"]}
    entries = user_client.get(f"/api/vehicles/{vehicle.id}/mileage").json()
    assert entries == [saved]


def test_a_second_mileage_on_the_same_date_replaces_the_first(
    call_tool, user_client, session, vehicle, today
):
    service = save(session, new_service(vehicle, service_date=today, mileage=85_100))
    save(session, new_reading(vehicle, reading_date=DAY_BEFORE, mileage=85_000))
    inputs = {"vehicle_id": vehicle.id, "date": "2026-12-24"}

    first = read_saved(call_tool("add_mileage", **inputs, mileage=85_200))
    second = read_saved(call_tool("add_mileage", **inputs, mileage=85_150))

    # The service of the same day and the entry of the day before don't count.
    assert first["replaced_mileage"] is None
    assert second["replaced_mileage"] == 85_200
    entries = user_client.get(f"/api/vehicles/{vehicle.id}/mileage").json()
    assert [entry["mileage"] for entry in entries] == [85_150, 85_000]
    [logged] = user_client.get(f"/api/vehicles/{vehicle.id}/services").json()
    assert (logged["id"], logged["mileage"]) == (service.id, 85_100)


def test_a_change_at_the_same_moment_is_replaced_too(
    call_tool, session, monkeypatch, vehicle, today
):
    save(session, new_reading(vehicle, reading_date=today, mileage=85_200))

    def wait_for_the_lock(tool_session, locked_vehicle):
        """Another request changes the entry before the tool gets the lock."""
        tool_session.execute(
            update(OdometerReading).values(mileage=85_300),
            execution_options={"synchronize_session": False},
        )
        lock_vehicle(tool_session, locked_vehicle)

    monkeypatch.setattr("app.mcp_server.lock_vehicle", wait_for_the_lock)
    inputs = get_inputs("add_mileage", vehicle.id, mileage=85_200)

    assert read_saved(call_tool("add_mileage", **inputs))["replaced_mileage"] == 85_300
    assert session.scalars(select(OdometerReading.mileage)).all() == [85_200]


# add_service


def test_a_service_is_saved_like_by_the_api(
    call_tool, user_client, session, user, vehicle, today
):
    second = save(session, new_vehicle(user))
    oil, other_oil = (
        save(session, new_item(each, name="Oil")) for each in (vehicle, second)
    )
    save(session, new_item(vehicle, name="Not done"))
    values = {
        "date": "2026-12-20",
        "mileage": 85_100,
        "price": 95.5,
        "note": " New door lock ",
    }

    saved = read_saved(
        call_tool("add_service", vehicle_id=vehicle.id, item_ids=[oil.id], **values)
    )
    by_api = user_client.post(
        f"/api/vehicles/{second.id}/services",
        json=values | {"item_ids": [other_oil.id]},
    ).json()

    assert saved == {
        "id": saved["id"],
        "date": "2026-12-20",
        "mileage": 85_100,
        "price": "95.50",
        "note": "New door lock",
        "items": [{"id": oil.id, "name": "Oil", "is_deleted": False}],
    }
    by_api["items"][0]["id"] = oil.id
    assert saved == by_api | {"id": saved["id"]}
    assert user_client.get(f"/api/vehicles/{vehicle.id}/services").json() == [saved]


def test_a_service_with_only_a_note_is_saved(call_tool, vehicle, today):
    saved = read_saved(
        call_tool("add_service", **get_inputs("add_service", vehicle.id))
    )

    assert saved["note"] == "New door lock"
    assert saved["items"] == []
    assert saved["price"] is None


def test_after_a_service_the_item_is_no_longer_upcoming(
    call_tool, session, vehicle, today
):
    oil = save(
        session,
        new_item(vehicle, name="Oil", interval_km=15_000, interval_months=12),
    )
    [before] = read_answer(call_tool("get_upcoming"))

    inputs = get_inputs("add_service", vehicle.id, item_ids=[oil.id])
    read_saved(call_tool("add_service", **inputs))

    [after] = read_answer(call_tool("get_upcoming"))
    assert [item["name"] for item in before["unknown"]] == ["Oil"]
    assert after["overdue"] == after["due_soon"] == after["unknown"] == []


# Errors of the writing tools


@pytest.fixture
def last_entry(session, vehicle, today) -> OdometerReading:
    return save(
        session,
        new_reading(vehicle, reading_date=date(2026, 12, 19), mileage=84_800),
    )


@pytest.mark.usefixtures("last_entry")
@pytest.mark.parametrize("tool", WRITING_TOOLS)
@pytest.mark.parametrize(
    ("changes", "sentence"),
    [
        ({"date": "2026-12-25"}, "date: The date can't be in the future"),
        ({"date": "1899-12-31"}, "date: The date can't be before 1 January 1900"),
        ({"mileage": -1}, "mileage: Input should be greater than or equal to 0"),
        (
            {"mileage": 10_000_000},
            "mileage: Input should be less than or equal to 9999999",
        ),
        (
            {"mileage": 84_799},
            "The mileage has to be at least 84,800 km (2026-12-19)",
        ),
        (
            {"date": "2026-12-18", "mileage": 84_801},
            "The mileage has to be at most 84,800 km (2026-12-19)",
        ),
        (
            {"date": "0026-12-24", "mileage": -1},
            "date: The date can't be before 1 January 1900; "
            "mileage: Input should be greater than or equal to 0",
        ),
    ],
)
def test_a_wrong_date_or_mileage_gives_its_sentence_and_saves_nothing(
    call_tool, session, vehicle, tool, changes, sentence
):
    rows = all_rows(session)

    result = call_tool(tool, **get_inputs(tool, vehicle.id, **changes))

    assert read_error(result, tool) == sentence
    assert all_rows(session) == rows


@pytest.mark.usefixtures("today")
@pytest.mark.parametrize("tool", WRITING_TOOLS)
def test_the_first_day_of_1900_is_accepted(call_tool, vehicle, tool):
    inputs = get_inputs(tool, vehicle.id, date="1900-01-01", mileage=0)

    assert read_saved(call_tool(tool, **inputs))["date"] == "1900-01-01"


@pytest.mark.usefixtures("last_entry")
@pytest.mark.parametrize(
    "wrong", ["expiry item", "deleted item", "item of another vehicle", "missing item"]
)
def test_an_item_that_cannot_be_ticked_saves_nothing(
    call_tool, session, user, vehicle, wrong
):
    second = save(session, new_vehicle(user))
    right = save(session, new_item(vehicle, name="Oil"))
    wrong_ids = {
        "expiry item": save(
            session, new_item(vehicle, name="Insurance", kind="expiry")
        ).id,
        "deleted item": save(
            session, new_item(vehicle, name="Wipers", deleted_at=datetime.now(UTC))
        ).id,
        "item of another vehicle": save(session, new_item(second)).id,
        "missing item": MISSING_ID,
    }
    rows = all_rows(session)
    inputs = get_inputs(
        "add_service", vehicle.id, item_ids=[right.id, wrong_ids[wrong]]
    )

    sentence = read_error(call_tool("add_service", **inputs), "add_service")

    assert (
        sentence
        == "item_ids: Only current regular items of this vehicle can be ticked"
    )
    assert all_rows(session) == rows


@pytest.mark.usefixtures("last_entry")
@pytest.mark.parametrize(
    ("changes", "sentence"),
    [
        ({"note": None}, "A service needs at least one item or a note"),
        ({"note": "   "}, "A service needs at least one item or a note"),
        ({"price": -1}, "price: Input should be greater than or equal to 0"),
        (
            {"price": "1.234"},
            "price: Decimal input should have no more than 2 decimal places",
        ),
        (
            {"note": "x" * 2_001},
            "note: Value should have at most 2000 items after validation, not 2001",
        ),
        ({"item_ids": [0]}, "item_ids: Input should be greater than or equal to 1"),
    ],
)
def test_other_wrong_inputs_of_a_service_save_nothing(
    call_tool, session, vehicle, changes, sentence
):
    rows = all_rows(session)

    inputs = get_inputs("add_service", vehicle.id, **changes)
    result = call_tool("add_service", **inputs)

    assert read_error(result, "add_service") == sentence
    assert all_rows(session) == rows


@pytest.mark.usefixtures("last_entry")
@pytest.mark.parametrize("tool", WRITING_TOOLS)
@pytest.mark.parametrize(
    ("name", "value"),
    [
        ("date", "yesterday"),
        ("mileage", "a lot"),
        ("mileage", 85_000.5),
        ("vehicle_id", 0),
        ("vehicle_id", 2**31),
        ("date", MISSING),
        ("mileage", MISSING),
        ("vehicle_id", MISSING),
    ],
)
def test_an_input_in_a_wrong_form_is_refused_with_its_name(
    call_tool, session, vehicle, tool, name, value
):
    rows = all_rows(session)
    inputs = get_inputs(tool, vehicle.id) | {name: value}
    if value is MISSING:
        del inputs[name]

    sentence = read_error(call_tool(tool, **inputs), tool)

    assert sentence.splitlines()[1] == name
    assert all_rows(session) == rows
