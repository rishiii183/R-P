"""Paper repository for storing and retrieving canonical papers and provenance."""

from __future__ import annotations

from collections.abc import Mapping
from typing import Any, Protocol
from uuid import UUID

from app.core.config import Settings
from app.db.pool import get_db_connection
from app.providers.models import CanonicalPaper


def row_to_canonical_paper(
    row: Mapping[str, Any], authors: list[str] | None = None
) -> CanonicalPaper:
    """Build a CanonicalPaper from a public.papers database row."""
    return CanonicalPaper.model_validate(
        {
            "canonical_id": row["canonical_id"],
            "normalized_title": row["normalized_title"],
            "title": row["title"],
            "abstract": row["abstract"],
            "authors": authors or [],
            "doi": row["doi"],
            "publisher_publication_date": row["publisher_publication_date"],
            "publication_year": row["publication_year"],
            "first_submitted_at": row["first_submitted_at"],
            "repository_updated_at": row["repository_updated_at"],
            "venue": row["venue"],
            "publication_type": row["publication_type"],
            "is_preprint": row["is_preprint"],
            "language_code": row["language_code"],
            "open_access_status": row["open_access_status"],
            "landing_page_url": row["landing_page_url"],
            "oa_pdf_url": row["oa_pdf_url"],
            "metadata_confidence": row["metadata_confidence"],
            "indexed_at": row["indexed_at"],
        }
    )


async def fetch_authors_by_paper(cur: Any, paper_ids: list[UUID]) -> dict[UUID, list[str]]:
    """Batch-load ordered author names for a list of canonical paper IDs."""
    authors_by_paper: dict[UUID, list[str]] = {}
    if not paper_ids:
        return authors_by_paper
    await cur.execute(
        """
        select paper_id, author_name
        from public.paper_authors
        where paper_id = any(%s)
        order by author_order asc
        """,
        (paper_ids,),
    )
    for row in await cur.fetchall():
        authors_by_paper.setdefault(row["paper_id"], []).append(str(row["author_name"]))
    return authors_by_paper


class PaperRepository(Protocol):
    """Persistence contract for canonical papers."""

    async def get_by_id(self, paper_id: UUID) -> CanonicalPaper | None: ...

    async def upsert_many(self, papers: list[CanonicalPaper]) -> list[CanonicalPaper]: ...


class InMemoryPaperRepository:
    """In-memory paper repository for unit tests and local dry runs."""

    def __init__(self) -> None:
        self._papers: dict[UUID, CanonicalPaper] = {}

    async def get_by_id(self, paper_id: UUID) -> CanonicalPaper | None:
        return self._papers.get(paper_id)

    async def upsert_many(self, papers: list[CanonicalPaper]) -> list[CanonicalPaper]:
        for paper in papers:
            self._papers[paper.canonical_id] = paper
        return papers


class PostgresPaperRepository:
    """Postgres-backed paper repository (reads/writes canonical papers)."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    async def get_by_id(self, paper_id: UUID) -> CanonicalPaper | None:
        async with get_db_connection(self._database_url) as conn, conn.cursor() as cur:
            await cur.execute(
                """
                select id as canonical_id, normalized_title, title, abstract, doi,
                       publisher_publication_date, publication_year,
                       first_submitted_at, repository_updated_at, venue,
                       publication_type, is_preprint, language_code,
                       open_access_status, landing_page_url, oa_pdf_url,
                       metadata_confidence, created_at as indexed_at
                from public.papers
                where id = %s
                """,
                (paper_id,),
            )
            row = await cur.fetchone()
            if not row:
                return None

            authors_map = await fetch_authors_by_paper(cur, [paper_id])
            return row_to_canonical_paper(row, authors=authors_map.get(paper_id, []))

    async def upsert_many(self, papers: list[CanonicalPaper]) -> list[CanonicalPaper]:
        if not papers:
            return []
        saved_papers: list[CanonicalPaper] = []
        async with get_db_connection(self._database_url) as conn, conn.cursor() as cur:
            lower_dois = list({p.doi.lower() for p in papers if p.doi})
            doi_to_id: dict[str, UUID] = {}
            if lower_dois:
                await cur.execute(
                    "select lower(doi) as ldoi, id from public.papers where lower(doi) = any(%s)",
                    (lower_dois,),
                )
                for row in await cur.fetchall():
                    doi_to_id[str(row["ldoi"])] = row["id"]

            paper_rows: list[tuple[Any, ...]] = []
            author_rows: list[tuple[Any, ...]] = []
            source_rows: list[tuple[Any, ...]] = []

            for paper in papers:
                if paper.doi:
                    existing_id = doi_to_id.get(paper.doi.lower())
                    if existing_id and existing_id != paper.canonical_id:
                        paper = paper.model_copy(update={"canonical_id": existing_id})
                saved_papers.append(paper)
                paper_rows.append(
                    (
                        paper.canonical_id,
                        paper.normalized_title,
                        paper.title,
                        paper.abstract,
                        paper.doi,
                        paper.publisher_publication_date,
                        paper.publication_year,
                        paper.first_submitted_at,
                        paper.repository_updated_at,
                        paper.venue,
                        paper.publication_type,
                        paper.is_preprint,
                        paper.language_code,
                        paper.open_access_status,
                        paper.landing_page_url,
                        paper.oa_pdf_url,
                        paper.metadata_confidence,
                    )
                )
                author_rows.extend(
                    (paper.canonical_id, order, author_name)
                    for order, author_name in enumerate(paper.authors, start=1)
                )
                source_rows.extend(
                    (
                        paper.canonical_id,
                        src.provider,
                        src.provider_record_id,
                        src.source_url,
                        src.source_first_submitted_at,
                        src.source_updated_at,
                        src.source_publication_date,
                        src.retrieved_at,
                    )
                    for src in paper.metadata_sources
                )

            await cur.executemany(
                """
                insert into public.papers (
                    id, normalized_title, title, abstract, doi,
                    publisher_publication_date, publication_year,
                    first_submitted_at, repository_updated_at, venue,
                    publication_type, is_preprint, language_code,
                    open_access_status, landing_page_url, oa_pdf_url,
                    metadata_confidence
                ) values (
                    %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s
                )
                on conflict (id) do update set
                    abstract = coalesce(excluded.abstract, public.papers.abstract),
                    doi = coalesce(excluded.doi, public.papers.doi),
                    publisher_publication_date = coalesce(
                        excluded.publisher_publication_date,
                        public.papers.publisher_publication_date
                    ),
                    oa_pdf_url = coalesce(excluded.oa_pdf_url, public.papers.oa_pdf_url),
                    updated_at = now()
                """,
                paper_rows,
            )
            if author_rows:
                await cur.executemany(
                    """
                    insert into public.paper_authors (paper_id, author_order, author_name)
                    values (%s, %s, %s)
                    on conflict (paper_id, author_order) do update set
                        author_name = excluded.author_name
                    """,
                    author_rows,
                )
            if source_rows:
                await cur.executemany(
                    """
                    insert into public.paper_source_records (
                        paper_id, provider, provider_record_id, source_url,
                        source_first_submitted_at, source_updated_at,
                        source_publication_date, retrieved_at
                    ) values (%s, %s, %s, %s, %s, %s, %s, %s)
                    on conflict (provider, provider_record_id) do update set
                        paper_id = excluded.paper_id,
                        retrieved_at = excluded.retrieved_at
                    """,
                    source_rows,
                )
            await conn.commit()
        return saved_papers


def get_paper_repository(settings: Settings) -> PaperRepository:
    """Create the configured paper repository."""
    return PostgresPaperRepository(settings.database_url)
