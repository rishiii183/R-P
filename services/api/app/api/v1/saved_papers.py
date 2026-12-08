"""Saved papers endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, Response

from app.api.v1.papers import _paper_repo_dep
from app.api.v1.recommendations import _rec_repo_dep
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.errors import AppError
from app.db.paper_repo import PaperRepository
from app.db.recommendation_repo import RecommendationRepository
from app.providers.models import CanonicalPaper

router = APIRouter(prefix="/saved-papers", tags=["saved-papers"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]
PaperRepoDep = Annotated[PaperRepository, Depends(_paper_repo_dep)]
RecRepoDep = Annotated[RecommendationRepository, Depends(_rec_repo_dep)]


@router.get("", response_model=list[CanonicalPaper])
async def list_saved_papers(
    user: CurrentUserDep,
    rec_repo: RecRepoDep,
) -> list[CanonicalPaper]:
    """List papers saved by the authenticated student."""
    return await rec_repo.list_saved_papers(user.user_id)


@router.put("/{paper_id}", status_code=204)
async def save_paper(
    paper_id: UUID,
    user: CurrentUserDep,
    paper_repo: PaperRepoDep,
    rec_repo: RecRepoDep,
) -> Response:
    """Save a paper to the student's list."""
    paper = await paper_repo.get_by_id(paper_id)
    if paper is None:
        raise AppError(code="NOT_FOUND", message="Paper not found.", status_code=404)
    await rec_repo.save_paper(user.user_id, paper)
    return Response(status_code=204)


@router.delete("/{paper_id}", status_code=204)
async def unsave_paper(
    paper_id: UUID,
    user: CurrentUserDep,
    rec_repo: RecRepoDep,
) -> Response:
    """Remove a paper from the student's saved list."""
    await rec_repo.unsave_paper(user.user_id, paper_id)
    return Response(status_code=204)
