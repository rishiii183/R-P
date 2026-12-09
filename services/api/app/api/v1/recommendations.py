"""Recommendation run endpoints and background execution."""

from __future__ import annotations

import asyncio
import logging
from functools import lru_cache
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends

from app.api.v1.me import _repo_dep as _profile_repo_dep
from app.api.v1.papers import _paper_repo_dep
from app.api.v1.schemas import MeResponse
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import require_rate_limit
from app.db.paper_repo import PaperRepository
from app.db.profile_repo import ProfileRepository
from app.db.recommendation_repo import RecommendationRepository, get_recommendation_repository
from app.providers.arxiv import ArxivAdapter
from app.providers.http import TTLCache
from app.providers.models import CanonicalPaper, ProviderName, RawPaperRecord, SearchQuery
from app.providers.openalex import OpenAlexAdapter
from app.providers.retrieval import ResearchRetrievalService
from app.providers.semantic_scholar import SemanticScholarAdapter
from app.recommendation.engine import (
    build_search_queries,
    compute_date_window,
    rank_and_select_papers,
)
from app.recommendation.schemas import (
    DateWindow,
    RecommendationRunCreated,
    RecommendationRunRequest,
    RecommendationRunSummary,
    RecommendedPaperOut,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/recommendation-runs", tags=["recommendations"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def _rec_repo_dep(
    settings: Annotated[Settings, Depends(get_settings)],
) -> RecommendationRepository:
    return get_recommendation_repository(settings)


_shared_retrieval_cache: TTLCache[list[RawPaperRecord]] = TTLCache(ttl_seconds=900.0)


@lru_cache(maxsize=2)
def _cached_retrieval_service(s2_key: str, oa_key: str) -> ResearchRetrievalService:
    return ResearchRetrievalService(
        providers=[
            ArxivAdapter(),
            SemanticScholarAdapter(api_key=s2_key),
            OpenAlexAdapter(api_key=oa_key),
        ],
        cache=_shared_retrieval_cache,
    )


def _retrieval_dep(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ResearchRetrievalService:
    return _cached_retrieval_service(
        settings.semantic_scholar_api_key,
        settings.openalex_api_key,
    )


ProfileRepoDep = Annotated[ProfileRepository, Depends(_profile_repo_dep)]
PaperRepoDep = Annotated[PaperRepository, Depends(_paper_repo_dep)]
RecRepoDep = Annotated[RecommendationRepository, Depends(_rec_repo_dep)]
RetrievalDep = Annotated[ResearchRetrievalService, Depends(_retrieval_dep)]


async def execute_recommendation_run(
    *,
    run_id: UUID,
    me: MeResponse,
    req: RecommendationRunRequest,
    queries: list[SearchQuery],
    date_window: DateWindow,
    retrieval: ResearchRetrievalService,
    paper_repo: PaperRepository,
    rec_repo: RecommendationRepository,
) -> None:
    """Execute retrieval, deduplication, ranking, and persistence for a run."""
    try:
        await rec_repo.update_run_status(
            run_id, status="running", progress_stage="searching_sources"
        )

        all_papers: list[CanonicalPaper] = []
        used_set: set[ProviderName] = set()
        unavail_set: set[ProviderName] = set()

        query_results = await asyncio.gather(*(retrieval.search(q) for q in queries))
        for res in query_results:
            all_papers.extend(res.papers)
            used_set.update(res.sources_used)
            unavail_set.update(res.sources_unavailable)

        sources_used = sorted(used_set)
        sources_unavailable = sorted(unavail_set - used_set)

        if not sources_used:
            await rec_repo.update_run_status(
                run_id,
                status="failed",
                progress_stage="failed",
                sources_used=[],
                sources_unavailable=sources_unavailable,
                error_message="All scholarly sources were unavailable. Please retry shortly.",
            )
            return

        await rec_repo.update_run_status(
            run_id, status="running", progress_stage="merging_duplicates"
        )
        # Re-deduplicate across multiple queries via unique canonical_id or title
        unique_by_id: dict[UUID, CanonicalPaper] = {}
        seen_keys: set[tuple[str, str]] = set()
        for paper in all_papers:
            dedupe_key = (
                paper.doi or paper.arxiv_id or paper.normalized_title,
                paper.normalized_title,
            )
            if dedupe_key in seen_keys:
                continue
            seen_keys.add(dedupe_key)
            unique_by_id[paper.canonical_id] = paper
        deduped_papers = list(unique_by_id.values())

        await rec_repo.update_run_status(
            run_id, status="running", progress_stage="ranking_for_profile"
        )
        ranked = rank_and_select_papers(
            deduped_papers,
            me=me,
            req=req,
            queries=queries,
            date_window=date_window,
        )

        if ranked:
            persisted_papers = await paper_repo.upsert_many([item.paper for item in ranked])
            ranked = [
                item.model_copy(update={"paper": persisted})
                for item, persisted in zip(ranked, persisted_papers, strict=True)
            ]
            await rec_repo.save_results(run_id, ranked)

        await rec_repo.update_run_status(
            run_id,
            status="succeeded",
            progress_stage="complete",
            sources_used=sources_used,
            sources_unavailable=sources_unavailable,
            recommendation_count=len(ranked),
        )
    except Exception as exc:
        logger.exception("Recommendation run %s failed: %s", run_id, type(exc).__name__)
        await rec_repo.update_run_status(
            run_id,
            status="failed",
            progress_stage="failed",
            error_message="Recommendation processing failed. Please try again.",
        )


@router.post(
    "",
    status_code=202,
    response_model=RecommendationRunCreated,
    dependencies=[
        Depends(require_rate_limit("recommendation_runs", max_requests=10, window_seconds=600))
    ],
)
async def create_recommendation_run(
    body: RecommendationRunRequest,
    background_tasks: BackgroundTasks,
    user: CurrentUserDep,
    profile_repo: ProfileRepoDep,
    paper_repo: PaperRepoDep,
    rec_repo: RecRepoDep,
    retrieval: RetrievalDep,
) -> RecommendationRunCreated:
    """Start a personalised recommendation job and return 202 Accepted."""
    me = await profile_repo.get_me(user.user_id, email=user.email)
    window_years = body.publication_window_years or (
        me.preferences.publication_window_years if me.preferences else 2
    )
    date_window = compute_date_window(window_years)
    queries = build_search_queries(me, body, date_window)

    run = await rec_repo.create_run(
        user_id=user.user_id,
        profile_snapshot=me.profile.model_dump() if me.profile else {},
        preferences_snapshot=me.preferences.model_dump() if me.preferences else {},
        query_plan=[q.model_dump(mode="json") for q in queries],
        date_window=date_window,
    )

    background_tasks.add_task(
        execute_recommendation_run,
        run_id=run.run_id,
        me=me,
        req=body,
        queries=queries,
        date_window=date_window,
        retrieval=retrieval,
        paper_repo=paper_repo,
        rec_repo=rec_repo,
    )

    return RecommendationRunCreated(
        run_id=run.run_id,
        status="queued",
        status_url=f"/v1/recommendation-runs/{run.run_id}",
    )


@router.get("", response_model=list[RecommendationRunSummary])
async def list_recommendation_runs(
    user: CurrentUserDep,
    rec_repo: RecRepoDep,
) -> list[RecommendationRunSummary]:
    """List recent recommendation runs owned by the authenticated student."""
    return await rec_repo.list_runs(user.user_id)


@router.get("/{run_id}", response_model=RecommendationRunSummary)
async def get_recommendation_run(
    run_id: UUID,
    user: CurrentUserDep,
    rec_repo: RecRepoDep,
) -> RecommendationRunSummary:
    """Get status and summary of a recommendation run."""
    run = await rec_repo.get_run(user.user_id, run_id)
    if run is None:
        raise AppError(code="NOT_FOUND", message="Recommendation run not found.", status_code=404)
    return run


@router.get("/{run_id}/results", response_model=list[RecommendedPaperOut])
async def get_recommendation_run_results(
    run_id: UUID,
    user: CurrentUserDep,
    rec_repo: RecRepoDep,
) -> list[RecommendedPaperOut]:
    """Get ranked recommendations for a completed run."""
    results = await rec_repo.get_run_results(user.user_id, run_id)
    if results is None:
        raise AppError(code="NOT_FOUND", message="Recommendation run not found.", status_code=404)
    return results
