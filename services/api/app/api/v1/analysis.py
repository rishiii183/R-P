"""Paper analysis endpoints (/v1/papers/{paper_id}/analysis)."""

from __future__ import annotations

import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends

from app.api.v1.papers import _paper_repo_dep
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.rate_limit import require_rate_limit
from app.db.analysis_repo import AnalysisRepository, get_analysis_repository
from app.db.paper_repo import PaperRepository
from app.paper_analysis.analyzer import analyze_paper_deterministically
from app.paper_analysis.ingestion import ingest_paper_content
from app.paper_analysis.schemas import (
    AnalysisRequest,
    JobCreatedResponse,
    PaperAnalysisResult,
)
from app.providers.models import CanonicalPaper

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/papers", tags=["paper-analysis"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def _analysis_repo_dep(
    settings: Annotated[Settings, Depends(get_settings)],
) -> AnalysisRepository:
    return get_analysis_repository(settings)


PaperRepoDep = Annotated[PaperRepository, Depends(_paper_repo_dep)]
AnalysisRepoDep = Annotated[AnalysisRepository, Depends(_analysis_repo_dep)]


async def execute_paper_analysis_job(
    *,
    job_id: UUID,
    paper: CanonicalPaper,
    request: AnalysisRequest,
    analysis_repo: AnalysisRepository,
) -> None:
    """Ingest permitted text, run evidence-grounded analysis, and cache result."""
    try:
        await analysis_repo.update_job(job_id, status="running", progress_stage="reading_paper")
        ingested = await ingest_paper_content(
            paper,
            allow_full_text=request.analysis_depth == "full_if_available",
        )

        cached = await analysis_repo.get_cached_analysis(
            paper.canonical_id, ingested.content_hash, "1.0"
        )
        if cached is not None:
            await analysis_repo.update_job(
                job_id,
                status="succeeded",
                progress_stage="complete",
                result_reference=cached.analysis_id,
            )
            return

        await analysis_repo.update_job(
            job_id, status="running", progress_stage="building_evidence_map"
        )
        analysis = analyze_paper_deterministically(paper, ingested)
        await analysis_repo.save_analysis(analysis)

        await analysis_repo.update_job(
            job_id,
            status="succeeded",
            progress_stage="complete",
            result_reference=analysis.analysis_id,
        )
    except Exception as exc:
        logger.exception("Paper analysis job %s failed: %s", job_id, type(exc).__name__)
        await analysis_repo.update_job(
            job_id,
            status="failed",
            progress_stage="failed",
            error_message="Paper analysis failed. Please try again.",
        )


@router.post(
    "/{paper_id}/analysis",
    status_code=202,
    response_model=JobCreatedResponse,
    dependencies=[
        Depends(require_rate_limit("paper_analysis", max_requests=15, window_seconds=3600))
    ],
)
async def start_paper_analysis(
    paper_id: UUID,
    body: AnalysisRequest,
    background_tasks: BackgroundTasks,
    user: CurrentUserDep,
    paper_repo: PaperRepoDep,
    analysis_repo: AnalysisRepoDep,
) -> JobCreatedResponse:
    """Queue an evidence-grounded analysis job for a paper."""
    paper = await paper_repo.get_by_id(paper_id)
    if paper is None:
        raise AppError(code="NOT_FOUND", message="Paper not found.", status_code=404)

    job = await analysis_repo.create_job(
        user_id=user.user_id,
        job_type="paper_analysis",
        payload={"paper_id": str(paper_id), **body.model_dump()},
    )
    background_tasks.add_task(
        execute_paper_analysis_job,
        job_id=job.job_id,
        paper=paper,
        request=body,
        analysis_repo=analysis_repo,
    )
    return JobCreatedResponse(
        job_id=job.job_id,
        status="queued",
        status_url=f"/v1/jobs/{job.job_id}",
    )


@router.get("/{paper_id}/analysis", response_model=PaperAnalysisResult)
async def get_paper_analysis(
    paper_id: UUID,
    _user: CurrentUserDep,
    analysis_repo: AnalysisRepoDep,
) -> PaperAnalysisResult:
    """Return the latest cached structured analysis for a paper."""
    analysis = await analysis_repo.get_latest_analysis(paper_id)
    if analysis is None:
        raise AppError(
            code="NOT_FOUND",
            message="Paper analysis has not been generated yet.",
            status_code=404,
        )
    return analysis
