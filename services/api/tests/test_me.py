"""Unit tests for JWT auth, /v1/me endpoints, and cross-user isolation."""

from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient

from app.api.v1.me import _repo_dep
from app.core.config import Settings, get_settings
from app.db.profile_repo import InMemoryProfileRepository
from app.main import create_app

TEST_SECRET = "test-jwt-secret-at-least-32-bytes-long"
TEST_SUPABASE_URL = "https://example.supabase.co"


def _make_token(
    user_id: UUID,
    *,
    secret: str = TEST_SECRET,
    exp_delta: timedelta = timedelta(hours=1),
    audience: str = "authenticated",
) -> str:
    now = datetime.now(UTC)
    payload = {
        "sub": str(user_id),
        "email": f"{user_id}@student.example.edu",
        "aud": audience,
        "iss": f"{TEST_SUPABASE_URL}/auth/v1",
        "exp": int((now + exp_delta).timestamp()),
    }
    return jwt.encode(payload, secret, algorithm="HS256")


def _build_test_client() -> tuple[TestClient, InMemoryProfileRepository]:
    app = create_app()
    repo = InMemoryProfileRepository()
    settings = Settings(
        supabase_url=TEST_SUPABASE_URL,
        supabase_jwt_secret=TEST_SECRET,
        supabase_jwt_audience="authenticated",
    )
    app.dependency_overrides[get_settings] = lambda: settings
    app.dependency_overrides[_repo_dep] = lambda: repo
    return TestClient(app), repo


def test_me_requires_bearer_token() -> None:
    client, _ = _build_test_client()
    response = client.get("/v1/me")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_me_rejects_expired_token() -> None:
    client, _ = _build_test_client()
    token = _make_token(uuid4(), exp_delta=timedelta(minutes=-5))
    response = client.get("/v1/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "UNAUTHORIZED"


def test_onboarding_flow_and_user_isolation() -> None:
    client, _ = _build_test_client()
    user_a = uuid4()
    user_b = uuid4()
    headers_a = {"Authorization": f"Bearer {_make_token(user_a)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(user_b)}"}

    # Initial state
    res = client.get("/v1/me", headers=headers_a)
    assert res.status_code == 200
    assert res.json()["onboarding_complete"] is False

    # Save profile, skills, interests, preferences for user A
    assert (
        client.put(
            "/v1/me/profile",
            headers=headers_a,
            json={
                "display_name": "Rishi",
                "degree_name": "B.Tech",
                "branch_name": "Computer Science",
                "academic_year": 3,
                "domain_knowledge_level": "intermediate",
            },
        ).status_code
        == 200
    )
    assert (
        client.put(
            "/v1/me/skills",
            headers=headers_a,
            json={
                "skills": [
                    {"name": "Python", "category": "language", "proficiency": "comfortable"},
                    {"name": "python", "category": "language", "proficiency": "advanced"},
                ]
            },
        ).status_code
        == 200
    )
    assert (
        client.put(
            "/v1/me/interests",
            headers=headers_a,
            json={
                "interests": [
                    {
                        "domain": "cybersecurity",
                        "topic": "LLM prompt injection",
                        "priority": 1,
                    }
                ]
            },
        ).status_code
        == 200
    )
    assert (
        client.put(
            "/v1/me/preferences",
            headers=headers_a,
            json={
                "publication_window_years": 2,
                "project_types": ["prototype"],
                "hours_per_week": 8,
                "duration_weeks": 6,
                "team_preference": "solo",
                "budget_preference": "free_only",
                "include_preprints": True,
            },
        ).status_code
        == 200
    )

    me_a = client.get("/v1/me", headers=headers_a).json()
    assert me_a["onboarding_complete"] is True
    assert me_a["profile"]["academic_year"] == 3
    assert len(me_a["skills"]) == 1  # case-insensitive dedupe

    # User B must not see User A's data
    me_b = client.get("/v1/me", headers=headers_b).json()
    assert me_b["onboarding_complete"] is False
    assert me_b["profile"] is None
    assert me_b["skills"] == []

    # Deleting User A removes only User A
    del_res = client.delete("/v1/me", headers=headers_a)
    assert del_res.status_code == 204
    assert client.get("/v1/me", headers=headers_a).json()["profile"] is None
