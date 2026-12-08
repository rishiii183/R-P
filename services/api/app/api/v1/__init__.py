"""Version 1 API router."""

from fastapi import APIRouter

from app.api.v1.analysis import router as analysis_router
from app.api.v1.jobs import router as jobs_router
from app.api.v1.me import router as me_router
from app.api.v1.papers import router as papers_router
from app.api.v1.projects import router as projects_router
from app.api.v1.recommendations import router as recommendations_router
from app.api.v1.saved_papers import router as saved_papers_router

router = APIRouter(prefix="/v1")
router.include_router(me_router)
router.include_router(papers_router)
router.include_router(analysis_router)
router.include_router(jobs_router)
router.include_router(projects_router)
router.include_router(recommendations_router)
router.include_router(saved_papers_router)
