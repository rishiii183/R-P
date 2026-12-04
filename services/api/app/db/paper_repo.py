"""Paper repository for storing and retrieving canonical papers and provenance."""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from app.core.config import Settings
from app.core.errors import AppError
from app.providers.models import CanonicalPaper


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
        if not self._database_url:
            raise AppError(
                code="DATABASE_UNCONFIGURED",
                message="Database connection is not configured.",
                status_code=503,
            )
        import psycopg
        from psycopg.rows import dict_row

        async with (
            await psycopg.AsyncConnection.connect(self._database_url, row_factory=dict_row) as conn,
            conn.cursor() as cur,
        ):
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

            await cur.execute(
                """
                select author_name from public.paper_authors
                where paper_id = %s
                order by author_order asc
                """,
                (paper_id,),
            )
            authors = [str(r["author_name"]) for r in await cur.fetchall()]
            row["authors"] = authors
            return CanonicalPaper.model_validate(row)

    async def upsert_many(self, papers: list[CanonicalPaper]) -> list[CanonicalPaper]:
        if not self._database_url:
            raise AppError(
                code="DATABASE_UNCONFIGURED",
                message="Database connection is not configured.",
                status_code=503,
            )
        import psycopg

        async with (
            await psycopg.AsyncConnection.connect(self._database_url) as conn,
            conn.cursor() as cur,
        ):
            for paper in papers:
                await cur.execute(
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
                    ),
                )
            await conn.commit()
        return papers


def get_paper_repository(settings: Settings) -> PaperRepository:
    """Create the configured paper repository."""
    return PostgresPaperRepository(settings.database_url)
