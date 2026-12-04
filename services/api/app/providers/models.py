"""Canonical paper, provenance, and provider adapter schemas."""

from __future__ import annotations

from datetime import date, datetime
from typing import Any, Literal
from uuid import UUID, uuid4

from pydantic import BaseModel, Field

ProviderName = Literal["arxiv", "semantic_scholar", "openalex", "crossref", "unpaywall"]
OpenAccessStatus = Literal["open_access", "closed", "hybrid", "bronze", "unknown"]
MetadataConfidence = Literal["high", "medium", "low", "unknown"]


class SearchQuery(BaseModel):
    """Normalized query passed to scholarly provider adapters."""

    query_text: str = Field(min_length=1, max_length=300)
    date_from: date | None = None
    date_to: date | None = None
    max_results: int = Field(default=20, ge=1, le=100)


class RawPaperRecord(BaseModel):
    """Provider-specific paper record before cross-source deduplication."""

    provider: ProviderName
    provider_record_id: str
    title: str
    abstract: str | None = None
    authors: list[str] = Field(default_factory=list)
    doi: str | None = None
    arxiv_id: str | None = None
    semantic_scholar_id: str | None = None
    openalex_id: str | None = None
    publisher_publication_date: date | None = None
    publication_year: int | None = None
    first_submitted_at: datetime | None = None
    repository_updated_at: datetime | None = None
    version_label: str | None = None
    venue: str | None = None
    publication_type: str | None = None
    is_preprint: bool | None = None
    language_code: str | None = None
    open_access_status: OpenAccessStatus = "unknown"
    landing_page_url: str | None = None
    oa_pdf_url: str | None = None
    source_url: str | None = None
    raw_payload: dict[str, Any] = Field(default_factory=dict)
    retrieved_at: datetime


class SourceProvenance(BaseModel):
    """Preserved provider-level provenance attached to a canonical paper."""

    provider: ProviderName
    provider_record_id: str
    source_url: str | None = None
    source_first_submitted_at: datetime | None = None
    source_updated_at: datetime | None = None
    source_publication_date: date | None = None
    retrieved_at: datetime


class CanonicalPaper(BaseModel):
    """Deduplicated canonical academic work with field-level provenance."""

    canonical_id: UUID = Field(default_factory=uuid4)
    normalized_title: str
    title: str
    abstract: str | None = None
    authors: list[str] = Field(default_factory=list)
    doi: str | None = None
    arxiv_id: str | None = None
    semantic_scholar_id: str | None = None
    openalex_id: str | None = None
    publisher_publication_date: date | None = None
    publication_year: int | None = None
    first_submitted_at: datetime | None = None
    repository_updated_at: datetime | None = None
    version_label: str | None = None
    venue: str | None = None
    publication_type: str | None = None
    is_preprint: bool | None = None
    language_code: str | None = None
    open_access_status: OpenAccessStatus = "unknown"
    landing_page_url: str | None = None
    oa_pdf_url: str | None = None
    metadata_confidence: MetadataConfidence = "unknown"
    metadata_sources: list[SourceProvenance] = Field(default_factory=list)
    indexed_at: datetime


class RetrievalResult(BaseModel):
    """Result of a multi-provider scholarly retrieval run."""

    papers: list[CanonicalPaper] = Field(default_factory=list)
    sources_used: list[ProviderName] = Field(default_factory=list)
    sources_unavailable: list[ProviderName] = Field(default_factory=list)
    raw_count: int = 0
