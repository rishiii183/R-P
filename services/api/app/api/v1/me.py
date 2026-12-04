"""Authenticated student profile, skills, interests, and preferences endpoints."""

from typing import Annotated

from fastapi import APIRouter, Depends, Response

from app.api.v1.schemas import (
    InterestItem,
    InterestsUpdateRequest,
    MeResponse,
    PreferencesUpdateRequest,
    ProfileOut,
    ProfileUpdateRequest,
    SkillItem,
    SkillsUpdateRequest,
)
from app.core.auth import AuthenticatedUser, get_current_user
from app.core.config import Settings, get_settings
from app.db.profile_repo import ProfileRepository, get_profile_repository

router = APIRouter(prefix="/me", tags=["profile"])

CurrentUserDep = Annotated[AuthenticatedUser, Depends(get_current_user)]


def _repo_dep(settings: Annotated[Settings, Depends(get_settings)]) -> ProfileRepository:
    return get_profile_repository(settings)


RepoDep = Annotated[ProfileRepository, Depends(_repo_dep)]


@router.get("", response_model=MeResponse)
async def get_me(user: CurrentUserDep, repo: RepoDep) -> MeResponse:
    """Return the authenticated student's profile, skills, interests, and preferences."""
    return await repo.get_me(user.user_id, email=user.email)


@router.put("/profile", response_model=ProfileOut)
async def put_profile(
    body: ProfileUpdateRequest,
    user: CurrentUserDep,
    repo: RepoDep,
) -> ProfileOut:
    """Create or update the student's academic profile."""
    return await repo.upsert_profile(user.user_id, body)


@router.put("/skills", response_model=list[SkillItem])
async def put_skills(
    body: SkillsUpdateRequest,
    user: CurrentUserDep,
    repo: RepoDep,
) -> list[SkillItem]:
    """Replace the student's structured skills list."""
    return await repo.replace_skills(user.user_id, body.skills)


@router.put("/interests", response_model=list[InterestItem])
async def put_interests(
    body: InterestsUpdateRequest,
    user: CurrentUserDep,
    repo: RepoDep,
) -> list[InterestItem]:
    """Replace the student's research interests."""
    return await repo.replace_interests(user.user_id, body.interests)


@router.put("/preferences", response_model=PreferencesUpdateRequest)
async def put_preferences(
    body: PreferencesUpdateRequest,
    user: CurrentUserDep,
    repo: RepoDep,
) -> PreferencesUpdateRequest:
    """Create or update the student's project preferences and constraints."""
    return await repo.upsert_preferences(user.user_id, body)


@router.delete("", status_code=204)
async def delete_me(user: CurrentUserDep, repo: RepoDep) -> Response:
    """Delete all user-owned profile, preferences, projects, and saved papers."""
    await repo.delete_me(user.user_id)
    return Response(status_code=204)
