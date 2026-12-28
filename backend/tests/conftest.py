import asyncio
import os
from collections.abc import Callable, Iterator
from datetime import date
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from mcp import Client
from mcp.types import CallToolResult
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session, sessionmaker

BACKEND = Path(__file__).resolve().parent.parent

# Nothing from app may be imported at the top of this file. The app reads its
# settings on import, and pytest_configure has to replace them first.


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    test_database_url: str = ""


def pytest_configure() -> None:
    """Give the app the test database and other values than in .env.

    This way, tests never touch other data.
    """
    url = DatabaseSettings().test_database_url
    if not url:
        raise pytest.UsageError("TEST_DATABASE_URL is not set. See .env.example.")

    name = make_url(url).database or ""
    if not name.endswith("_test"):
        raise pytest.UsageError(
            f"TEST_DATABASE_URL points to '{name}'. The name must end in _test."
        )

    os.environ["DATABASE_URL"] = url
    os.environ["FRONTEND_URL"] = "http://frontend.test"
    os.environ["JWT_SECRET"] = "only for tests, not a real secret"
    os.environ["N8N_API_KEY"] = "only for tests, not a real key"
    # No test can reach n8n, and no work starts in the background by itself.
    os.environ["N8N_MCP_URL"] = ""
    os.environ["N8N_MCP_TOKEN"] = ""


@pytest.fixture(scope="session")
def alembic_config() -> Config:
    return Config(BACKEND / "alembic.ini")


@pytest.fixture(scope="session")
def migrated_database(alembic_config) -> None:
    """Empty the test database and run all migrations."""
    from app.database import engine

    with engine.begin() as connection:
        # pytest_configure has checked the name already. This deletes every
        # table, so it asks the database itself once more.
        name = connection.scalar(text("SELECT current_database()"))
        if not name.endswith("_test"):
            pytest.exit(f"'{name}' is not a test database.", returncode=1)
        connection.execute(text("DROP SCHEMA public CASCADE"))
        connection.execute(text("CREATE SCHEMA public"))
    command.upgrade(alembic_config, "head")


@pytest.fixture
def session(migrated_database) -> Iterator[Session]:
    """A database session. Everything it saves is undone after the test."""
    from app.database import engine

    with engine.connect() as connection:
        transaction = connection.begin()
        with Session(
            connection, join_transaction_mode="create_savepoint"
        ) as test_session:
            yield test_session
        transaction.rollback()


@pytest.fixture
def app_sessions(session, monkeypatch) -> None:
    """Give the app its own sessions on the connection of the test.

    What the app doesn't commit is lost after the request, just like in the real
    app. Everything it saves is undone after the test.
    """
    sessions = sessionmaker(
        session.get_bind(), join_transaction_mode="create_savepoint"
    )
    monkeypatch.setattr("app.database.SessionLocal", sessions)


@pytest.fixture
def client(app_sessions) -> Iterator[TestClient]:
    """A client for the API. Everything the API saves is undone after the test."""
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


@pytest.fixture
def call_tool(app_sessions, user, monkeypatch) -> Callable[..., CallToolResult]:
    """Call a tool of the MCP server, as the user of the fixture `user`."""
    from app.config import settings
    from app.mcp_server import mcp

    monkeypatch.setattr(settings, "mcp_user_email", user.email)

    def call(name: str, **inputs) -> CallToolResult:
        async def connect_and_call() -> CallToolResult:
            async with Client(mcp, raise_exceptions=True) as mcp_client:
                return await mcp_client.call_tool(name, inputs)

        return asyncio.run(connect_and_call())

    return call


@pytest.fixture
def user_client(client, user) -> TestClient:
    """The client, logged in as the user of the fixture `user`."""
    from helpers import login_header

    client.headers.update(login_header(user))
    return client


@pytest.fixture
def n8n_client(client) -> TestClient:
    """The client with the key of n8n."""
    from app.config import settings

    client.headers["X-API-Key"] = settings.n8n_api_key
    return client


@pytest.fixture
def today(monkeypatch) -> date:
    """Set today to the day of all examples in the phase 4 spec."""
    day = date(2026, 12, 24)
    monkeypatch.setattr("app.dates.today", lambda: day)
    return day


@pytest.fixture
def assert_refused(session) -> Callable[[object, str], None]:
    """Check that the database refuses a row because of one specific rule.

    The rule is the name of a constraint, or the name of a required column.
    """

    def check(row: object, rule: str) -> None:
        with pytest.raises(IntegrityError) as error, session.begin_nested():
            session.add(row)
        details = error.value.orig.diag
        assert rule in (details.constraint_name, details.column_name)

    return check


@pytest.fixture
def user(session):
    from app.models import User

    user = User(email="owner@example.com", password_hash="not a real hash")
    session.add(user)
    session.flush()
    return user


@pytest.fixture
def vehicle(session, user):
    from app.models import Vehicle

    vehicle = Vehicle(
        user_id=user.id,
        make="Volkswagen",
        model="Golf",
        year=2018,
        fuel_type="diesel",
        license_plate="W-12345A",
    )
    session.add(vehicle)
    session.flush()
    return vehicle
