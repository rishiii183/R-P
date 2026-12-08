"""Pydantic schemas for recommendation runs, ranked results, saved papers, and feedback."""

from __future__ import annotations

from datetime import date, datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

from app.providers.models import CanonicalPaper, ProviderName

FitLabel = Literal["strong_fit", "good_fit", "stretch"]
DifficultyEstimate = Literal["accessible", "intermediate", "advanced", "stretch"]
SignalStatus = Literal["found", "partial", "not_found", "unknown"]
RunStatus = Literal["queued", "running", "retrying", "succeeded", "failed", "cancelled"]
PaperGenre = Literal[
    "survey_tutorial",
    "applied_tool",
    "benchmark_dataset",
    "theory_proof",
    "general",
]


class VocabularyTerm(BaseModel):
    """Plain-English primer for an academic or technical term in the paper."""

    term: str
    plain_explanation: str


class DateWindow(BaseModel):
    """Inclusive date range applied during retrieval and filtering."""

    from_date: date
    to_date: date


class RecommendationRunRequest(BaseModel):
    """POST /v1/recommendation-runs request body."""

    topic_override: str | None = Field(default=None, max_length=200)
    domains: list[str] = Field(default_factory=list, max_length=10)
    publication_window_years: int | None = Field(default=None, ge=1, le=20)
    must_have_open_access_full_text: bool = False
    max_results: int = Field(default=6, ge=1, le=6)


class RecommendationRunCreated(BaseModel):
    """202 Accepted response when starting a recommendation run."""

    run_id: UUID
    status: RunStatus
    status_url: str


class RecommendationRunSummary(BaseModel):
    """GET /v1/recommendation-runs/{run_id} status and summary."""

    run_id: UUID
    status: RunStatus
    progress_stage: str
    sources_used: list[ProviderName] = Field(default_factory=list)
    sources_unavailable: list[ProviderName] = Field(default_factory=list)
    date_window: DateWindow
    recommendation_count: int = 0
    error_message: str | None = None
    created_at: datetime
    completed_at: datetime | None = None


class SkillGapItem(BaseModel):
    """Skill or prerequisite gap identified for the student."""

    skill: str
    current_level: str
    gap: Literal["none", "low", "medium", "high"]
    reason: str
    learning_outcome: str | None = None


class BuildabilitySignals(BaseModel):
    """Evidence-backed buildability indicators."""

    method_clarity: SignalStatus = "unknown"
    dataset: SignalStatus = "unknown"
    code: SignalStatus = "unknown"
    compute: SignalStatus = "unknown"
    open_access: SignalStatus = "unknown"


class ScoreBreakdown(BaseModel):
    """Transparent component scores (each 0.0 to 1.0) and weighted total."""

    interest_relevance: float
    skill_fit: float
    buildability: float
    preference_fit: float
    freshness: float
    evidence_quality: float
    total: float


class RecommendedPaperOut(BaseModel):
    """Single ranked recommendation returned to the student."""

    rank_position: int
    paper: CanonicalPaper
    score_breakdown: ScoreBreakdown
    fit_label: FitLabel
    difficulty_estimate: DifficultyEstimate
    student_readiness_tier: int = 2
    paper_complexity_tier: int = 2
    paper_genre: PaperGenre = "general"
    vocabulary_primer: list[VocabularyTerm] = Field(default_factory=list)
    why_recommended: list[str]
    skill_gaps: list[SkillGapItem]
    buildability: BuildabilitySignals
    important_caveat: str


class PaperFeedbackRequest(BaseModel):
    """POST /v1/papers/{paper_id}/feedback request body."""

    relevance: Literal["relevant", "not_relevant"]
    difficulty_feedback: Literal["too_easy", "right_level", "too_difficult"]
    would_build: bool
    reason: str | None = Field(default=None, max_length=500)


class PaperFeedbackOut(PaperFeedbackRequest):
    """Stored paper feedback confirmation."""

    paper_id: UUID
    user_id: UUID
    created_at: datetime
