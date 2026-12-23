from app.config import settings


def test_cors_allows_the_frontend(client):
    response = client.get("/api/health", headers={"Origin": settings.frontend_url})

    assert response.headers["access-control-allow-origin"] == settings.frontend_url


def test_cors_does_not_allow_another_address(client):
    response = client.get("/api/health", headers={"Origin": "http://other.test"})

    assert "access-control-allow-origin" not in response.headers
