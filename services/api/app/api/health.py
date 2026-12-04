"""Health and readiness endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from app.core.config import Settings, get_settings

router = APIRouter(tags=["health"])
SettingsDep = Annotated[Settings, Depends(get_settings)]


class HealthResponse(BaseModel):
    """Service liveness payload."""

    status: str
    service: str
    environment: str
    version: str


class ReadinessChecks(BaseModel):
    """Dependency readiness indicators."""

    database: str


class ReadinessResponse(BaseModel):
    """Service readiness payload."""

    status: str
    checks: ReadinessChecks


@router.get("/health", response_model=HealthResponse)
async def health(settings: SettingsDep) -> HealthResponse:
    """Liveness check."""
    return HealthResponse(
        status="ok",
        service=settings.app_name,
        environment=settings.app_env,
        version=settings.app_version,
    )


@router.get("/ready", response_model=ReadinessResponse)
async def ready(settings: SettingsDep) -> ReadinessResponse:
    """Readiness check verifying required configuration is present."""
    db_status = "ok" if settings.database_url else "unconfigured"
    overall = "ready" if db_status == "ok" else "not_ready"
    return ReadinessResponse(
        status=overall,
        checks=ReadinessChecks(database=db_status),
    )
