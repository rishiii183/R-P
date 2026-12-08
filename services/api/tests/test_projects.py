"""Unit tests for project blueprints, Gemini adapter, quality gate, and isolation."""

from __future__ import annotations

import json
from datetime import UTC, datetime, timedelta
from uuid import UUID, uuid4

import httpx
import jwt
import pytest
from fastapi.testclient import TestClient

from app.api.v1.analysis import _analysis_repo_dep
from app.api.v1.me import _repo_dep as _profile_repo_dep
from app.api.v1.papers import _paper_repo_dep
from app.api.v1.projects import _llm_dep, _project_repo_dep
from app.api.v1.schemas import MeResponse, SkillItem
from app.core.config import Settings, get_settings
from app.core.llm import GeminiLLMClient, LLMError
from app.db.analysis_repo import InMemoryAnalysisRepository
from app.db.paper_repo import InMemoryPaperRepository
from app.db.profile_repo import InMemoryProfileRepository
from app.db.project_repo import InMemoryProjectRepository
from app.main import create_app
from app.paper_analysis.analyzer import analyze_paper_deterministically
from app.paper_analysis.ingestion import IngestedPaperContent
from app.paper_analysis.schemas import PaperTextChunk
from app.projects.generator import (
    audit_blueprint_quality,
    generate_blueprint_deterministically,
    generate_project_blueprint,
)
from app.projects.schemas import (
    CreateProjectFromPaperRequest,
    ProjectBlueprint,
    ProjectConstraints,
)
from app.providers.models import CanonicalPaper

TEST_SECRET = "test-jwt-secret-at-least-32-bytes-long"
TEST_SUPABASE_URL = "https://example.supabase.co"


def _make_token(user_id: UUID) -> str:
    return jwt.encode(
        {
            "sub": str(user_id),
            "aud": "authenticated",
            "iss": f"{TEST_SUPABASE_URL}/auth/v1",
            "exp": int((datetime.now(UTC) + timedelta(hours=1)).timestamp()),
        },
        TEST_SECRET,
        algorithm="HS256",
    )


def _sample_paper() -> CanonicalPaper:
    return CanonicalPaper(
        normalized_title="prompt injection defenses for agents",
        title="Prompt Injection Defenses for Agents",
        abstract=(
            "We address prompt injection attacks. We propose a two-stage Python classifier "
            "evaluated on a benchmark dataset using accuracy."
        ),
        authors=["Alice Researcher"],
        landing_page_url="https://arxiv.org/abs/2601.00001",
        indexed_at=datetime.now(UTC),
    )


def test_deterministic_blueprint_downgrades_abstract_only_reproduction() -> None:
    paper = _sample_paper()
    ingested = IngestedPaperContent(
        evidence_mode="abstract_only",
        limitation_notice="Abstract only.",
        content_hash="hash1",
        chunks=[
            PaperTextChunk(
                chunk_id="abstract-1",
                section="Abstract",
                page=None,
                text=paper.abstract or "",
                retrieved_at=datetime.now(UTC),
            )
        ],
    )
    analysis = analyze_paper_deterministically(paper, ingested)
    me = MeResponse(
        user_id=uuid4(),
        skills=[SkillItem(name="Python", category="language", proficiency="comfortable")],
    )
    req = CreateProjectFromPaperRequest(
        paper_id=paper.canonical_id,
        project_type="faithful_reproduction_attempt",
        constraints=ProjectConstraints(duration_weeks=4, hours_per_week=5.0),
    )

    blueprint = generate_blueprint_deterministically(
        paper=paper, analysis=analysis, me=me, request=req
    )
    assert blueprint.project_type == "core_method_prototype"
    assert sum(m.estimated_hours for m in blueprint.milestones) <= 20.0
    assert audit_blueprint_quality(blueprint, analysis=analysis, request=req) == []


async def test_gemini_llm_client_parses_structured_output_and_falls_back_on_error() -> None:
    paper = _sample_paper()
    ingested = IngestedPaperContent(
        evidence_mode="abstract_only",
        limitation_notice="Abstract only.",
        content_hash="hash1",
        chunks=[
            PaperTextChunk(
                chunk_id="abstract-1",
                section="Abstract",
                page=None,
                text=paper.abstract or "",
                retrieved_at=datetime.now(UTC),
            )
        ],
    )
    analysis = analyze_paper_deterministically(paper, ingested)
    me = MeResponse(user_id=uuid4())
    req = CreateProjectFromPaperRequest(paper_id=paper.canonical_id)
    sample_bp = generate_blueprint_deterministically(
        paper=paper, analysis=analysis, me=me, request=req
    )

    def ok_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {"content": {"parts": [{"text": json.dumps(sample_bp.model_dump())}]}}
                ]
            },
        )

    client_ok = httpx.AsyncClient(transport=httpx.MockTransport(ok_handler))
    gemini_ok = GeminiLLMClient(api_key="test-key", client=client_ok)
    parsed = await gemini_ok.generate_structured(system="sys", user="usr", schema=ProjectBlueprint)
    assert parsed.title == sample_bp.title
    await client_ok.aclose()

    # Failure falls back cleanly to deterministic blueprint
    def err_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(500, json={"error": "server error"})

    client_err = httpx.AsyncClient(transport=httpx.MockTransport(err_handler))
    gemini_err = GeminiLLMClient(api_key="test-key", client=client_err)
    with pytest.raises(LLMError):
        await gemini_err.generate_structured(system="sys", user="usr", schema=ProjectBlueprint)

    fallback_bp = await generate_project_blueprint(
        paper=paper, analysis=analysis, me=me, request=req, llm_client=gemini_err
    )
    assert fallback_bp.model_provider == "deterministic"
    await client_err.aclose()


def test_projects_api_lifecycle_and_isolation() -> None:
    app = create_app()
    profile_repo = InMemoryProfileRepository()
    paper_repo = InMemoryPaperRepository()
    analysis_repo = InMemoryAnalysisRepository()
    project_repo = InMemoryProjectRepository()

    app.dependency_overrides[get_settings] = lambda: Settings(
        supabase_url=TEST_SUPABASE_URL,
        supabase_jwt_secret=TEST_SECRET,
        supabase_jwt_audience="authenticated",
    )
    app.dependency_overrides[_profile_repo_dep] = lambda: profile_repo
    app.dependency_overrides[_paper_repo_dep] = lambda: paper_repo
    app.dependency_overrides[_analysis_repo_dep] = lambda: analysis_repo
    app.dependency_overrides[_project_repo_dep] = lambda: project_repo
    app.dependency_overrides[_llm_dep] = lambda: None

    paper = _sample_paper()
    paper_repo._papers[paper.canonical_id] = paper

    user_a = uuid4()
    user_b = uuid4()
    headers_a = {"Authorization": f"Bearer {_make_token(user_a)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(user_b)}"}
    client = TestClient(app)

    create_res = client.post(
        "/v1/projects/from-paper",
        headers=headers_a,
        json={"paper_id": str(paper.canonical_id), "project_type": "core_method_prototype"},
    )
    assert create_res.status_code == 202
    job_id = create_res.json()["job_id"]

    job = client.get(f"/v1/jobs/{job_id}", headers=headers_a).json()
    assert job["status"] == "succeeded"
    project_id = job["result_reference"]

    proj_res = client.get(f"/v1/projects/{project_id}", headers=headers_a)
    assert proj_res.status_code == 200
    proj = proj_res.json()
    assert len(proj["tasks"]) == 4

    # Cross-user isolation
    assert client.get(f"/v1/projects/{project_id}", headers=headers_b).status_code == 404

    # Update project & task
    task_id = proj["tasks"][0]["id"]
    task_res = client.patch(
        f"/v1/projects/{project_id}/tasks/{task_id}",
        headers=headers_a,
        json={"status": "done"},
    )
    assert task_res.status_code == 200
    assert task_res.json()["status"] == "done"

    listed = client.get("/v1/projects", headers=headers_a).json()
    assert len(listed) == 1
    assert listed[0]["done_count"] == 1
