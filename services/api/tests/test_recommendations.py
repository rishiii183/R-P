"""Unit tests for recommendation engine, run lifecycle, saved papers, and isolation."""

from __future__ import annotations

from datetime import UTC, date, datetime, timedelta
from uuid import UUID, uuid4

import jwt
from fastapi.testclient import TestClient

from app.api.v1.me import _repo_dep as _profile_repo_dep
from app.api.v1.papers import _paper_repo_dep, _rec_repo_dep_for_papers
from app.api.v1.recommendations import _rec_repo_dep, _retrieval_dep
from app.api.v1.schemas import (
    InterestItem,
    MeResponse,
    PreferencesUpdateRequest,
    ProfileOut,
    SkillItem,
)
from app.core.config import Settings, get_settings
from app.db.paper_repo import InMemoryPaperRepository
from app.db.profile_repo import InMemoryProfileRepository
from app.db.recommendation_repo import InMemoryRecommendationRepository
from app.main import create_app
from app.providers.models import CanonicalPaper, RawPaperRecord, SearchQuery, SourceProvenance
from app.providers.normalizer import normalize_title
from app.providers.retrieval import ResearchRetrievalService
from app.recommendation.engine import (
    build_search_queries,
    compute_date_window,
    rank_and_select_papers,
)
from app.recommendation.schemas import RecommendationRunRequest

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


def _sample_paper(
    title: str,
    *,
    abstract: str = (
        "We propose a lightweight Python pipeline for prompt injection detection "
        "using a benchmark dataset."
    ),
    author: str = "Alice Researcher",
    pub_date: date | None = None,
    is_preprint: bool = False,
    oa_pdf_url: str | None = "https://example.org/paper.pdf",
) -> CanonicalPaper:
    now = datetime.now(UTC)
    effective_date = pub_date or (date.today() - timedelta(days=30))
    return CanonicalPaper(
        normalized_title=normalize_title(title),
        title=title,
        abstract=abstract,
        authors=[author],
        doi=f"10.1234/{uuid4().hex[:8]}",
        publisher_publication_date=effective_date,
        publication_year=effective_date.year,
        is_preprint=is_preprint,
        open_access_status="open_access" if oa_pdf_url else "closed",
        landing_page_url="https://example.org/paper",
        oa_pdf_url=oa_pdf_url,
        metadata_confidence="high",
        metadata_sources=[
            SourceProvenance(
                provider="openalex",
                provider_record_id=uuid4().hex[:8],
                source_publication_date=effective_date,
                retrieved_at=now,
            )
        ],
        indexed_at=now,
    )


def _sample_me(user_id: UUID) -> MeResponse:
    return MeResponse(
        user_id=user_id,
        skills=[SkillItem(name="Python", category="language", proficiency="comfortable")],
        interests=[
            InterestItem(domain="cybersecurity", topic="prompt injection detection", priority=1)
        ],
        preferences=PreferencesUpdateRequest(
            publication_window_years=2,
            project_types=["prototype"],
            include_preprints=True,
        ),
        onboarding_complete=True,
    )


def test_fewer_than_six_never_pads_weak_matches() -> None:
    me = _sample_me(uuid4())
    req = RecommendationRunRequest(topic_override="prompt injection detection", max_results=6)
    window = compute_date_window(2)
    queries = build_search_queries(me, req, window)

    good_paper = _sample_paper("Prompt Injection Detection for Tool Agents")
    old_paper = _sample_paper(
        "Old Prompt Injection Survey",
        pub_date=date.today() - timedelta(days=365 * 5),
    )
    irrelevant_no_abstract = _sample_paper(
        "Quantum Topology in Condensed Matter",
        abstract="",
        oa_pdf_url=None,
    )

    ranked = rank_and_select_papers(
        [good_paper, old_paper, irrelevant_no_abstract],
        me=me,
        req=req,
        queries=queries,
        date_window=window,
    )
    assert len(ranked) == 1
    assert ranked[0].rank_position == 1
    assert ranked[0].paper.canonical_id == good_paper.canonical_id
    assert ranked[0].buildability.dataset == "found"


def test_diversity_pass_limits_near_duplicate_title_stems() -> None:
    me = _sample_me(uuid4())
    req = RecommendationRunRequest(topic_override="prompt injection detection", max_results=6)
    window = compute_date_window(2)
    queries = build_search_queries(me, req, window)

    papers = [
        _sample_paper("Prompt Injection Detection System Alpha", author="Author One"),
        _sample_paper("Prompt Injection Detection System Beta", author="Author Two"),
        _sample_paper("Input Filtering Benchmark for LLMs", author="Author Three"),
    ]
    ranked = rank_and_select_papers(papers, me=me, req=req, queries=queries, date_window=window)
    titles = [r.paper.title for r in ranked]
    assert len(titles) == 2
    assert "Input Filtering Benchmark for LLMs" in titles


class _StubProvider:
    provider_name = "openalex"

    async def search(self, query: SearchQuery) -> list[RawPaperRecord]:
        _ = query
        today = date.today()
        return [
            RawPaperRecord(
                provider="openalex",
                provider_record_id="W100",
                title="Prompt Injection Detection Benchmark in Python",
                abstract=(
                    "We present a lightweight Python benchmark dataset and open-source pipeline "
                    "for prompt injection detection."
                ),
                authors=["Alice Researcher"],
                doi="10.1234/pi.2026.100",
                publisher_publication_date=today - timedelta(days=20),
                publication_year=today.year,
                is_preprint=False,
                open_access_status="open_access",
                landing_page_url="https://example.org/w100",
                oa_pdf_url="https://example.org/w100.pdf",
                retrieved_at=datetime.now(UTC),
            )
        ]

    async def get_by_identifier(self, identifier: str) -> RawPaperRecord | None:
        _ = identifier
        return None


def test_recommendation_run_end_to_end_and_isolation() -> None:
    app = create_app()
    profile_repo = InMemoryProfileRepository()
    paper_repo = InMemoryPaperRepository()
    rec_repo = InMemoryRecommendationRepository()
    retrieval = ResearchRetrievalService(providers=[_StubProvider()])  # type: ignore[list-item]

    app.dependency_overrides[get_settings] = lambda: Settings(
        supabase_url=TEST_SUPABASE_URL,
        supabase_jwt_secret=TEST_SECRET,
        supabase_jwt_audience="authenticated",
    )
    app.dependency_overrides[_profile_repo_dep] = lambda: profile_repo
    app.dependency_overrides[_paper_repo_dep] = lambda: paper_repo
    app.dependency_overrides[_rec_repo_dep] = lambda: rec_repo
    app.dependency_overrides[_rec_repo_dep_for_papers] = lambda: rec_repo
    app.dependency_overrides[_retrieval_dep] = lambda: retrieval

    user_a = uuid4()
    user_b = uuid4()
    headers_a = {"Authorization": f"Bearer {_make_token(user_a)}"}
    headers_b = {"Authorization": f"Bearer {_make_token(user_b)}"}

    client = TestClient(app)

    # Start recommendation run (202 Accepted)
    create_res = client.post(
        "/v1/recommendation-runs",
        headers=headers_a,
        json={"topic_override": "prompt injection detection", "max_results": 6},
    )
    assert create_res.status_code == 202
    run_id = create_res.json()["run_id"]

    # BackgroundTasks runs before TestClient returns
    status_res = client.get(f"/v1/recommendation-runs/{run_id}", headers=headers_a)
    assert status_res.status_code == 200
    assert status_res.json()["status"] == "succeeded"
    assert status_res.json()["recommendation_count"] == 1

    results_res = client.get(f"/v1/recommendation-runs/{run_id}/results", headers=headers_a)
    assert results_res.status_code == 200
    results = results_res.json()
    assert len(results) == 1
    paper_id = results[0]["paper"]["canonical_id"]

    # User B cannot access User A's run
    assert client.get(f"/v1/recommendation-runs/{run_id}", headers=headers_b).status_code == 404

    # Save, list, feedback, unsave
    assert client.put(f"/v1/saved-papers/{paper_id}", headers=headers_a).status_code == 204
    saved = client.get("/v1/saved-papers", headers=headers_a).json()
    assert len(saved) == 1

    fb_res = client.post(
        f"/v1/papers/{paper_id}/feedback",
        headers=headers_a,
        json={
            "relevance": "relevant",
            "difficulty_feedback": "right_level",
            "would_build": True,
        },
    )
    assert fb_res.status_code == 200

    assert client.delete(f"/v1/saved-papers/{paper_id}", headers=headers_a).status_code == 204
    assert client.get("/v1/saved-papers", headers=headers_a).json() == []


def test_first_year_beginner_is_protected_from_phd_quantum_theory() -> None:
    user_id = uuid4()
    first_year_me = MeResponse(
        user_id=user_id,
        profile=ProfileOut(
            user_id=user_id,
            degree_name="B.Tech",
            branch_name="Computer Science",
            academic_year=1,
            domain_knowledge_level="beginner",
        ),
        skills=[SkillItem(name="Python", category="language", proficiency="basic")],
        interests=[
            InterestItem(domain="artificial_intelligence", topic="quantum computing", priority=1)
        ],
        preferences=PreferencesUpdateRequest(
            publication_window_years=2,
            project_types=["prototype"],
        ),
        onboarding_complete=True,
    )
    req = RecommendationRunRequest(topic_override="quantum computing", max_results=6)
    window = compute_date_window(2)
    queries = build_search_queries(first_year_me, req, window)
    assert any("tutorial survey implementation" in q.query_text for q in queries)

    phd_quantum = _sample_paper(
        "Non-Abelian Surface Codes in Hilbert Space for Quantum Error Correction",
        abstract=(
            "We prove Theorem 1 and Lemma 2 on Hamiltonian decoherence and asymptotic lower "
            "bounds for fault-tolerant quantum error correction."
        ),
        author="Dr. Theory",
    )
    beginner_quantum = _sample_paper(
        "A Practical Tutorial on Quantum Computing Circuits with Qiskit",
        abstract=(
            "This beginner-friendly survey and open-source Python Qiskit simulator framework "
            "introduces qubit gates and quantum circuits on CPU."
        ),
        author="Prof. Teacher",
    )

    ranked = rank_and_select_papers(
        [phd_quantum, beginner_quantum],
        me=first_year_me,
        req=req,
        queries=queries,
        date_window=window,
    )
    assert len(ranked) == 2
    assert ranked[0].paper.canonical_id == beginner_quantum.canonical_id
    assert ranked[0].student_readiness_tier == 1
    assert ranked[0].paper_genre == "survey_tutorial"
    assert any(t.term == "Qubit & Quantum Gate" for t in ranked[0].vocabulary_primer)

    # PhD paper must NEVER be marked accessible or strong_fit for a Tier-1 beginner
    assert ranked[1].paper.canonical_id == phd_quantum.canonical_id
    assert ranked[1].fit_label == "stretch"
    assert ranked[1].difficulty_estimate == "stretch"
    assert ranked[1].paper_complexity_tier == 4
    assert "3+ years" in ranked[1].important_caveat
