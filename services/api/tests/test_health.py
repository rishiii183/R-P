"""Unit tests for health, readiness, request ID, and error formatting."""

from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import create_app


def test_health_endpoint() -> None:
    app = create_app()
    client = TestClient(app)
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["service"] == "research-to-project-api"
    assert "X-Request-ID" in response.headers


def test_request_id_is_propagated() -> None:
    app = create_app()
    client = TestClient(app)
    response = client.get("/health", headers={"X-Request-ID": "req-123"})
    assert response.status_code == 200
    assert response.headers["X-Request-ID"] == "req-123"


def test_ready_unconfigured_without_database_url() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(database_url="")
    client = TestClient(app)
    response = client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "not_ready"
    assert body["checks"]["database"] == "unconfigured"


def test_ready_configured_with_database_url() -> None:
    app = create_app()
    app.dependency_overrides[get_settings] = lambda: Settings(
        database_url="postgresql://localhost:5432/postgres"
    )
    client = TestClient(app)
    response = client.get("/ready")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ready"
    assert body["checks"]["database"] == "ok"
