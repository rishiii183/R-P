"""Pydantic schemas for paper ingestion, structured analysis, evidence map, and jobs."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

EvidenceMode = Literal["full_text", "abstract_only"]
ClaimType = Literal["paper_fact", "metadata_fact", "platform_inference"]
SupportLevel = Literal["direct", "indirect", "metadata_only"]
JobStatus = Literal["queued", "running", "retrying", "succeeded", "failed", "cancelled"]


class PaperTextChunk(BaseModel):
    """Section- and page-indexed chunk of extracted paper text."""

    chunk_id: str
    section: str
    page: int | None = None
    text: str
    source_url: str | None = None
    retrieved_at: datetime


class EvidenceReference(BaseModel):
    """Traceable pointer from an analysis claim back to paper text or metadata."""

    evidence_id: str
    claim: str
    claim_type: ClaimType
    source_id: str
    section: str
    page: int | None = None
    support_level: SupportLevel
    excerpt: str


class PaperIdentityAnalysis(BaseModel):
    """Identity block inside a structured analysis."""

    title: str
    authors: list[str] = Field(default_factory=list)
    doi: str | None = None
    arxiv_id: str | None = None
    publication_status: Literal["peer_reviewed", "preprint", "unknown"] = "unknown"


class ClaimWithEvidence(BaseModel):
    """Single research claim linked to evidence IDs."""

    claim: str
    evidence_refs: list[str] = Field(default_factory=list)


class ResearchProblemAnalysis(BaseModel):
    """Problem statement and evidence references."""

    summary: str
    evidence_refs: list[str] = Field(default_factory=list)


class MethodologyAnalysis(BaseModel):
    """Methodological breakdown from the paper."""

    overview: str
    components: list[str] = Field(default_factory=list)
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    evidence_refs: list[str] = Field(default_factory=list)


class ExperimentsAnalysis(BaseModel):
    """Experimental setup reported in accessible text."""

    datasets: list[str] = Field(default_factory=list)
    baselines: list[str] = Field(default_factory=list)
    metrics: list[str] = Field(default_factory=list)
    reported_results: list[str] = Field(default_factory=list)
    compute_requirements: Literal["known", "unknown"] = "unknown"
    compute_details: str | None = None


class LimitationsAnalysis(BaseModel):
    """Limitations separated by author-stated vs platform-inferred."""

    author_stated: list[str] = Field(default_factory=list)
    platform_inferred: list[str] = Field(default_factory=list)


class PaperAnalysisResult(BaseModel):
    """Complete evidence-grounded analysis for a canonical paper."""

    analysis_id: UUID
    paper_id: UUID
    evidence_mode: EvidenceMode
    limitation_notice: str
    source_content_hash: str
    analysis_schema_version: str = "1.0"
    model_provider: str
    model_name: str
    paper_identity: PaperIdentityAnalysis
    research_problem: ResearchProblemAnalysis
    contributions: list[ClaimWithEvidence] = Field(default_factory=list)
    methodology: MethodologyAnalysis
    experiments: ExperimentsAnalysis
    limitations: LimitationsAnalysis
    prerequisites: list[str] = Field(default_factory=list)
    missing_information: list[str] = Field(default_factory=list)
    evidence_map: list[EvidenceReference] = Field(default_factory=list)
    created_at: datetime


class AnalysisRequest(BaseModel):
    """POST /v1/papers/{paper_id}/analysis request body."""

    analysis_depth: Literal["full_if_available", "abstract_only"] = "full_if_available"
    preferred_language: str = Field(default="en", max_length=10)


class JobCreatedResponse(BaseModel):
    """202 Accepted response when queuing an async job."""

    job_id: UUID
    status: JobStatus
    status_url: str


class JobStatusResponse(BaseModel):
    """GET /v1/jobs/{job_id} status payload."""

    job_id: UUID
    job_type: str
    status: JobStatus
    progress_stage: str
    attempt: int = 1
    result_reference: UUID | None = None
    error_message: str | None = None
    created_at: datetime
    updated_at: datetime
