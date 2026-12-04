"""Normalization and cross-provider deduplication for scholarly records."""

from __future__ import annotations

import re
from datetime import UTC, datetime

from app.providers.arxiv import normalize_arxiv_identifier
from app.providers.models import (
    CanonicalPaper,
    MetadataConfidence,
    RawPaperRecord,
    SourceProvenance,
)

DOI_PREFIX_RE = re.compile(r"^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)", re.IGNORECASE)
NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")


def normalize_doi(raw_doi: str | None) -> str | None:
    """Normalize a DOI by stripping URL prefixes, lowercasing, and trimming punctuation."""
    if not raw_doi:
        return None
    cleaned = DOI_PREFIX_RE.sub("", raw_doi.strip()).strip().rstrip(".,;)")
    cleaned = cleaned.lower()
    return cleaned or None


def normalize_title(raw_title: str) -> str:
    """Normalize a paper title for conservative duplicate detection."""
    lowered = NON_ALNUM_RE.sub(" ", raw_title.lower())
    return " ".join(lowered.split())


def _first_author_surname(authors: list[str]) -> str | None:
    if not authors:
        return None
    parts = authors[0].strip().lower().split()
    return parts[-1] if parts else None


def _compute_confidence(sources: list[SourceProvenance], doi: str | None) -> MetadataConfidence:
    if len(sources) >= 2 and doi:
        return "high"
    if len(sources) >= 1 and (
        doi
        or sources[0].source_publication_date
        or sources[0].source_first_submitted_at
    ):
        return "medium"
    return "low"


def _to_provenance(rec: RawPaperRecord) -> SourceProvenance:
    return SourceProvenance(
        provider=rec.provider,
        provider_record_id=rec.provider_record_id,
        source_url=rec.source_url or rec.landing_page_url,
        source_first_submitted_at=rec.first_submitted_at,
        source_updated_at=rec.repository_updated_at,
        source_publication_date=rec.publisher_publication_date,
        retrieved_at=rec.retrieved_at,
    )


def _merge_into_canonical(target: CanonicalPaper, rec: RawPaperRecord) -> None:
    prov = _to_provenance(rec)
    existing_keys = {(s.provider, s.provider_record_id) for s in target.metadata_sources}
    if (prov.provider, prov.provider_record_id) not in existing_keys:
        target.metadata_sources.append(prov)

    norm_doi = normalize_doi(rec.doi)
    if not target.doi and norm_doi:
        target.doi = norm_doi

    if not target.arxiv_id and rec.arxiv_id:
        base_arxiv, ver = normalize_arxiv_identifier(rec.arxiv_id)
        target.arxiv_id = base_arxiv
        if not target.version_label and ver:
            target.version_label = ver

    if not target.semantic_scholar_id and rec.semantic_scholar_id:
        target.semantic_scholar_id = rec.semantic_scholar_id
    if not target.openalex_id and rec.openalex_id:
        target.openalex_id = rec.openalex_id

    if rec.abstract and (not target.abstract or len(rec.abstract) > len(target.abstract)):
        target.abstract = rec.abstract

    if not target.authors and rec.authors:
        target.authors = rec.authors

    if not target.publisher_publication_date and rec.publisher_publication_date:
        target.publisher_publication_date = rec.publisher_publication_date
    if not target.publication_year and rec.publication_year:
        target.publication_year = rec.publication_year
    if not target.first_submitted_at and rec.first_submitted_at:
        target.first_submitted_at = rec.first_submitted_at
    if not target.repository_updated_at and rec.repository_updated_at:
        target.repository_updated_at = rec.repository_updated_at
    if not target.version_label and rec.version_label:
        target.version_label = rec.version_label

    if not target.venue and rec.venue:
        target.venue = rec.venue
    if not target.publication_type and rec.publication_type:
        target.publication_type = rec.publication_type
    if target.is_preprint is None and rec.is_preprint is not None:
        target.is_preprint = rec.is_preprint
    if not target.language_code and rec.language_code:
        target.language_code = rec.language_code

    if target.open_access_status == "unknown" and rec.open_access_status != "unknown":
        target.open_access_status = rec.open_access_status
    if not target.oa_pdf_url and rec.oa_pdf_url:
        target.oa_pdf_url = rec.oa_pdf_url
    if not target.landing_page_url and rec.landing_page_url:
        target.landing_page_url = rec.landing_page_url

    target.metadata_confidence = _compute_confidence(target.metadata_sources, target.doi)


def deduplicate_records(records: list[RawPaperRecord]) -> list[CanonicalPaper]:
    """Normalize and deduplicate raw provider records while preserving provenance."""
    canonical_list: list[CanonicalPaper] = []
    by_doi: dict[str, CanonicalPaper] = {}
    by_arxiv: dict[str, CanonicalPaper] = {}
    by_s2: dict[str, CanonicalPaper] = {}
    by_oa: dict[str, CanonicalPaper] = {}
    by_title_author_year: dict[tuple[str, str, int], CanonicalPaper] = {}

    now = datetime.now(UTC)

    for rec in records:
        if not rec.title.strip():
            continue

        norm_doi = normalize_doi(rec.doi)
        base_arxiv: str | None = None
        version_label = rec.version_label
        if rec.arxiv_id:
            base_arxiv, parsed_ver = normalize_arxiv_identifier(rec.arxiv_id)
            version_label = version_label or parsed_ver

        norm_title = normalize_title(rec.title)
        surname = _first_author_surname(rec.authors)
        pub_year = rec.publication_year

        matched: CanonicalPaper | None = None
        if norm_doi and norm_doi in by_doi:
            matched = by_doi[norm_doi]
        elif base_arxiv and base_arxiv in by_arxiv:
            matched = by_arxiv[base_arxiv]
        elif rec.semantic_scholar_id and rec.semantic_scholar_id in by_s2:
            matched = by_s2[rec.semantic_scholar_id]
        elif rec.openalex_id and rec.openalex_id in by_oa:
            matched = by_oa[rec.openalex_id]
        elif (
            norm_title
            and surname
            and pub_year is not None
            and (norm_title, surname, pub_year) in by_title_author_year
        ):
            matched = by_title_author_year[(norm_title, surname, pub_year)]

        if matched is None:
            prov = _to_provenance(rec)
            matched = CanonicalPaper(
                normalized_title=norm_title,
                title=rec.title.strip(),
                abstract=rec.abstract,
                authors=rec.authors,
                doi=norm_doi,
                arxiv_id=base_arxiv,
                semantic_scholar_id=rec.semantic_scholar_id,
                openalex_id=rec.openalex_id,
                publisher_publication_date=rec.publisher_publication_date,
                publication_year=pub_year,
                first_submitted_at=rec.first_submitted_at,
                repository_updated_at=rec.repository_updated_at,
                version_label=version_label,
                venue=rec.venue,
                publication_type=rec.publication_type,
                is_preprint=rec.is_preprint,
                language_code=rec.language_code,
                open_access_status=rec.open_access_status,
                landing_page_url=rec.landing_page_url,
                oa_pdf_url=rec.oa_pdf_url,
                metadata_confidence=_compute_confidence([prov], norm_doi),
                metadata_sources=[prov],
                indexed_at=now,
            )
            canonical_list.append(matched)
        else:
            _merge_into_canonical(matched, rec)

        if matched.doi:
            by_doi[matched.doi] = matched
        if matched.arxiv_id:
            by_arxiv[matched.arxiv_id] = matched
        if matched.semantic_scholar_id:
            by_s2[matched.semantic_scholar_id] = matched
        if matched.openalex_id:
            by_oa[matched.openalex_id] = matched
        if norm_title and surname and pub_year is not None:
            by_title_author_year[(norm_title, surname, pub_year)] = matched

    return canonical_list
