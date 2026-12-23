import socket
from collections.abc import Iterator

import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from app.database import get_session
from app.main import app


@pytest.fixture
def unavailable_port(client) -> Iterator[int]:
    """Connect the app to a port where no database answers."""
    # The system picks a free port. The socket is closed again right away, so
    # nothing listens there and connections are refused immediately.
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    engine = create_engine(
        f"postgresql+psycopg://secretuser:secretpass@127.0.0.1:{port}/secretdb"
    )

    def get_broken_session() -> Iterator[Session]:
        with Session(engine) as session:
            yield session

    app.dependency_overrides[get_session] = get_broken_session
    yield port


def test_health_is_ok_when_the_database_answers(client):
    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "ok"}


def test_health_is_503_when_the_database_does_not_answer(client, unavailable_port):
    response = client.get("/api/health")

    assert response.status_code == 503
    assert response.json() == {"status": "error", "database": "unavailable"}


def test_connection_details_are_logged_but_not_returned(
    client, unavailable_port, caplog
):
    response = client.get("/api/health")

    assert str(unavailable_port) in caplog.text
    assert "secretpass" not in caplog.text
    for detail in ("secret", "127.0.0.1", str(unavailable_port)):
        assert detail not in response.text


def test_routes_outside_the_api_prefix_do_not_exist(client):
    assert client.get("/health").status_code == 404
    assert client.get("/docs").status_code == 404
    assert client.get("/api/docs").status_code == 200
