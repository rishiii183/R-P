"""Version 1 API router."""

from fastapi import APIRouter

from app.api.v1.me import router as me_router
from app.api.v1.papers import router as papers_router

router = APIRouter(prefix="/v1")
router.include_router(me_router)
router.include_router(papers_router)
