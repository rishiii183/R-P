"""Pydantic schemas for v1 profile, skills, interests, and preferences endpoints."""

from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

DomainKnowledgeLevel = Literal["beginner", "familiar", "intermediate", "advanced"]
SkillCategory = Literal["language", "framework", "tool", "concept", "hardware"]
SkillProficiency = Literal["learning", "basic", "comfortable", "advanced"]
TeamPreference = Literal["solo", "team", "either"]
BudgetPreference = Literal["free_only", "low_cost", "cloud_credits", "flexible"]


class ProfileUpdateRequest(BaseModel):
    """PUT /v1/me/profile request body."""

    display_name: str | None = Field(default=None, max_length=120)
    degree_name: str = Field(min_length=1, max_length=120)
    branch_name: str = Field(min_length=1, max_length=120)
    institution_name: str | None = Field(default=None, max_length=160)
    academic_year: int = Field(ge=1, le=8)
    domain_knowledge_level: DomainKnowledgeLevel
    profile_notes: str | None = Field(default=None, max_length=1000)


class ProfileOut(ProfileUpdateRequest):
    """Stored student profile."""

    user_id: UUID


class SkillItem(BaseModel):
    """Single structured technical skill."""

    name: str = Field(min_length=1, max_length=80)
    category: SkillCategory
    proficiency: SkillProficiency


class SkillsUpdateRequest(BaseModel):
    """PUT /v1/me/skills request body."""

    skills: list[SkillItem] = Field(max_length=50)


class InterestItem(BaseModel):
    """Single research interest entry."""

    domain: str = Field(min_length=1, max_length=80)
    topic: str = Field(min_length=1, max_length=200)
    priority: int = Field(default=3, ge=1, le=5)


class InterestsUpdateRequest(BaseModel):
    """PUT /v1/me/interests request body."""

    interests: list[InterestItem] = Field(max_length=25)


class HardwareConstraints(BaseModel):
    """Optional compute/hardware constraints."""

    gpu_available: bool = False
    cloud_available: bool = False
    notes: str | None = Field(default=None, max_length=300)


class PreferencesUpdateRequest(BaseModel):
    """PUT /v1/me/preferences request body."""

    publication_window_years: int = Field(default=2, ge=1, le=20)
    project_types: list[str] = Field(default_factory=list, max_length=10)
    hours_per_week: float | None = Field(default=None, gt=0, le=80)
    duration_weeks: int | None = Field(default=None, ge=1, le=52)
    team_preference: TeamPreference = "either"
    budget_preference: BudgetPreference = "free_only"
    hardware_constraints: HardwareConstraints = Field(default_factory=HardwareConstraints)
    include_preprints: bool = True


class MeResponse(BaseModel):
    """GET /v1/me composite response."""

    user_id: UUID
    email: str | None = None
    profile: ProfileOut | None = None
    skills: list[SkillItem] = Field(default_factory=list)
    interests: list[InterestItem] = Field(default_factory=list)
    preferences: PreferencesUpdateRequest | None = None
    onboarding_complete: bool = False
