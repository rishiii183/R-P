"""Security tests for HTTP headers and per-user rate limiting."""

from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from app.core.errors import AppError
from app.core.rate_limit import SlidingWindowRateLimiter
from app.main import create_app


def test_security_headers_are_set() -> None:
    client = TestClient(create_app())
    response = client.get("/health")
    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"


def test_rate_limiter_enforces_per_user_quota() -> None:
    limiter = SlidingWindowRateLimiter()
    user_a = uuid4()
    user_b = uuid4()

    limiter.check("recommendation_runs", user_a, max_requests=2, window_seconds=60)
    limiter.check("recommendation_runs", user_a, max_requests=2, window_seconds=60)

    with pytest.raises(AppError) as exc_info:
        limiter.check("recommendation_runs", user_a, max_requests=2, window_seconds=60)
    assert exc_info.value.code == "RESOURCE_LIMIT_REACHED"
    assert exc_info.value.status_code == 429

    # Separate user is unaffected
    limiter.check("recommendation_runs", user_b, max_requests=2, window_seconds=60)
