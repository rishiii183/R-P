"""Project blueprint generation and task workspace endpoints (/v1/projects)."""

from __future__ import annotations

import asyncio
import logging
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends

from app.api.v1.analysis import _analysis_repo_dep
from app.api.v1.me import _repo_dep as _profile_repo_dep
from app.api.v1.papers import _paper_repo_dep
from app.api.v1.schemas import MeResponse
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.core.llm import LLMClient, get_llm_client
from app.core.rate_limit import require_rate_limit
from app.db.analysis_repo import AnalysisRepository
from app.db.paper_repo import PaperRepository
from app.db.profile_repo import ProfileRepository
from app.db.project_repo import ProjectRepository, get_project_repository
from app.paper_analysis.analyzer import analyze_paper_deterministically
from app.paper_analysis.ingestion import ingest_paper_content
from app.paper_analysis.schemas import JobCreatedResponse
from app.projects.generator import generate_project_blueprint
from app.projects.schemas import (
    CreateProjectFromPaperRequest,
    ProjectOut,
    ProjectSummaryOut,
    ProjectTaskOut,
    ProjectTaskUpdateRequest,
    ProjectUpdateRequest,
)
from app.providers.models import CanonicalPaper

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/projects", tags=["projects"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def _project_repo_dep(
    settings: Annotated[Settings, Depends(get_settings)],
) -> ProjectRepository:
    return get_project_repository(settings)


def _llm_dep(settings: Annotated[Settings, Depends(get_settings)]) -> LLMClient | None:
    return get_llm_client(settings)


ProfileRepoDep = Annotated[ProfileRepository, Depends(_profile_repo_dep)]
PaperRepoDep = Annotated[PaperRepository, Depends(_paper_repo_dep)]
AnalysisRepoDep = Annotated[AnalysisRepository, Depends(_analysis_repo_dep)]
ProjectRepoDep = Annotated[ProjectRepository, Depends(_project_repo_dep)]
LLMDep = Annotated[LLMClient | None, Depends(_llm_dep)]


async def execute_project_generation_job(
    *,
    job_id: UUID,
    user_id: UUID,
    paper: CanonicalPaper,
    me: MeResponse,
    request: CreateProjectFromPaperRequest,
    analysis_repo: AnalysisRepository,
    project_repo: ProjectRepository,
    llm_client: LLMClient | None,
) -> None:
    """Run/reuse paper analysis, generate scoped blueprint, and persist project + tasks."""
    try:
        await analysis_repo.update_job(job_id, status="running", progress_stage="reading_paper")
        analysis = await analysis_repo.get_latest_analysis(paper.canonical_id)
        if analysis is None:
            ingested = await ingest_paper_content(paper, allow_full_text=True)
            analysis = analyze_paper_deterministically(paper, ingested)
            await analysis_repo.save_analysis(analysis)

        await analysis_repo.update_job(
            job_id, status="running", progress_stage="generating_project_plan"
        )
        blueprint = await generate_project_blueprint(
            paper=paper,
            analysis=analysis,
            me=me,
            request=request,
            llm_client=llm_client,
        )
        project = await project_repo.create_project(
            user_id=user_id,
            paper_id=paper.canonical_id,
            paper_analysis_id=analysis.analysis_id,
            blueprint=blueprint,
        )
        await analysis_repo.update_job(
            job_id,
            status="succeeded",
            progress_stage="complete",
            result_reference=project.id,
        )
    except Exception as exc:
        logger.exception("Project generation job %s failed: %s", job_id, type(exc).__name__)
        await analysis_repo.update_job(
            job_id,
            status="failed",
            progress_stage="failed",
            error_message="Project blueprint generation failed. Please try again.",
        )


@router.post(
    "/from-paper",
    status_code=202,
    response_model=JobCreatedResponse,
    dependencies=[
        Depends(require_rate_limit("project_generation", max_requests=10, window_seconds=3600))
    ],
)
async def create_project_from_paper(
    body: CreateProjectFromPaperRequest,
    background_tasks: BackgroundTasks,
    user: CurrentUserDep,
    profile_repo: ProfileRepoDep,
    paper_repo: PaperRepoDep,
    analysis_repo: AnalysisRepoDep,
    project_repo: ProjectRepoDep,
    llm_client: LLMDep,
) -> JobCreatedResponse:
    """Queue a student-specific project blueprint generation job."""
    paper, me = await asyncio.gather(
        paper_repo.get_by_id(body.paper_id),
        profile_repo.get_me(user.user_id, email=user.email),
    )
    if paper is None:
        raise AppError(code="NOT_FOUND", message="Paper not found.", status_code=404)
    job = await analysis_repo.create_job(
        user_id=user.user_id,
        job_type="project_blueprint",
        payload={"paper_id": str(body.paper_id), "project_type": body.project_type},
    )
    background_tasks.add_task(
        execute_project_generation_job,
        job_id=job.job_id,
        user_id=user.user_id,
        paper=paper,
        me=me,
        request=body,
        analysis_repo=analysis_repo,
        project_repo=project_repo,
        llm_client=llm_client,
    )
    return JobCreatedResponse(
        job_id=job.job_id,
        status="queued",
        status_url=f"/v1/jobs/{job.job_id}",
    )


@router.get("", response_model=list[ProjectSummaryOut])
async def list_projects(
    user: CurrentUserDep,
    project_repo: ProjectRepoDep,
) -> list[ProjectSummaryOut]:
    """List projects owned by the authenticated student."""
    return await project_repo.list_projects(user.user_id)


@router.get("/{project_id}", response_model=ProjectOut)
async def get_project(
    project_id: UUID,
    user: CurrentUserDep,
    project_repo: ProjectRepoDep,
) -> ProjectOut:
    """Get project blueprint and tasks."""
    project = await project_repo.get_project(user.user_id, project_id)
    if project is None:
        raise AppError(code="NOT_FOUND", message="Project not found.", status_code=404)
    return project


@router.patch("/{project_id}", response_model=ProjectOut)
async def update_project(
    project_id: UUID,
    body: ProjectUpdateRequest,
    user: CurrentUserDep,
    project_repo: ProjectRepoDep,
) -> ProjectOut:
    """Update project title or status."""
    project = await project_repo.update_project(user.user_id, project_id, body)
    if project is None:
        raise AppError(code="NOT_FOUND", message="Project not found.", status_code=404)
    return project


@router.patch("/{project_id}/tasks/{task_id}", response_model=ProjectTaskOut)
async def update_project_task(
    project_id: UUID,
    task_id: UUID,
    body: ProjectTaskUpdateRequest,
    user: CurrentUserDep,
    project_repo: ProjectRepoDep,
) -> ProjectTaskOut:
    """Update task status or notes."""
    task = await project_repo.update_task(user.user_id, project_id, task_id, body)
    if task is None:
        raise AppError(code="NOT_FOUND", message="Project task not found.", status_code=404)
    return task
