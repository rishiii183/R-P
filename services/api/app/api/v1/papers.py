"""Paper metadata and legal access endpoints."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings, get_settings
from app.core.errors import AppError
from app.db.paper_repo import PaperRepository, get_paper_repository
from app.providers.models import CanonicalPaper, OpenAccessStatus, SourceProvenance

router = APIRouter(prefix="/papers", tags=["papers"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def _paper_repo_dep(settings: Annotated[Settings, Depends(get_settings)]) -> PaperRepository:
    return get_paper_repository(settings)


PaperRepoDep = Annotated[PaperRepository, Depends(_paper_repo_dep)]


class PaperAccessResponse(BaseModel):
    """GET /v1/papers/{paper_id}/access response."""

    paper_id: UUID
    open_access_status: OpenAccessStatus
    landing_page_url: str | None = None
    oa_pdf_url: str | None = None
    sources: list[SourceProvenance]


@router.get("/{paper_id}", response_model=CanonicalPaper)
async def get_paper(
    paper_id: UUID,
    _user: CurrentUserDep,
    repo: PaperRepoDep,
) -> CanonicalPaper:
    """Return canonical paper metadata, provenance, and date semantics."""
    paper = await repo.get_by_id(paper_id)
    if paper is None:
        raise AppError(
            code="NOT_FOUND",
            message="Paper not found.",
            status_code=404,
        )
    return paper


@router.get("/{paper_id}/access", response_model=PaperAccessResponse)
async def get_paper_access(
    paper_id: UUID,
    _user: CurrentUserDep,
    repo: PaperRepoDep,
) -> PaperAccessResponse:
    """Return provider-supplied landing page and open-access links."""
    paper = await repo.get_by_id(paper_id)
    if paper is None:
        raise AppError(
            code="NOT_FOUND",
            message="Paper not found.",
            status_code=404,
        )
    return PaperAccessResponse(
        paper_id=paper.canonical_id,
        open_access_status=paper.open_access_status,
        landing_page_url=paper.landing_page_url,
        oa_pdf_url=paper.oa_pdf_url,
        sources=paper.metadata_sources,
    )
