"""Async job status endpoint (/v1/jobs/{job_id})."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from app.api.v1.analysis import _analysis_repo_dep
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.errors import AppError
from app.db.analysis_repo import AnalysisRepository
from app.paper_analysis.schemas import JobStatusResponse

router = APIRouter(prefix="/jobs", tags=["jobs"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]
AnalysisRepoDep = Annotated[AnalysisRepository, Depends(_analysis_repo_dep)]


@router.get("/{job_id}", response_model=JobStatusResponse)
async def get_job_status(
    job_id: UUID,
    user: CurrentUserDep,
    analysis_repo: AnalysisRepoDep,
) -> JobStatusResponse:
    """Return status and progress stage for a user-owned background job."""
    job = await analysis_repo.get_job(user.user_id, job_id)
    if job is None:
        raise AppError(code="NOT_FOUND", message="Job not found.", status_code=404)
    return job
