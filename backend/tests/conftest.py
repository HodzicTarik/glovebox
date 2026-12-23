import os
from collections.abc import Iterator
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

# Nothing from app may be imported at the top of this file. The app reads its
# settings on import, and pytest_configure has to replace them first.


class DatabaseSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=Path(__file__).resolve().parent.parent / ".env",
        extra="ignore",
        hide_input_in_errors=True,
    )

    test_database_url: str = ""


def pytest_configure() -> None:
    """Point the app to the test database, so tests never touch other data."""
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


@pytest.fixture
def client() -> Iterator[TestClient]:
    from app.main import app

    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()
