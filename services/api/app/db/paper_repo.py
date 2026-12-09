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
            await psycopg.AsyncConnection.connect(
                self._database_url, row_factory=dict_row, prepare_threshold=None
            ) as conn,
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
        from psycopg.rows import dict_row

        saved_papers: list[CanonicalPaper] = []
        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, row_factory=dict_row, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            for paper in papers:
                if paper.doi:
                    await cur.execute(
                        "select id from public.papers where lower(doi) = lower(%s) limit 1",
                        (paper.doi,),
                    )
                    existing = await cur.fetchone()
                    if existing and existing["id"] != paper.canonical_id:
                        paper = paper.model_copy(update={"canonical_id": existing["id"]})
                saved_papers.append(paper)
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
                for order, author_name in enumerate(paper.authors, start=1):
                    await cur.execute(
                        """
                        insert into public.paper_authors (paper_id, author_order, author_name)
                        values (%s, %s, %s)
                        on conflict (paper_id, author_order) do update set
                            author_name = excluded.author_name
                        """,
                        (paper.canonical_id, order, author_name),
                    )
                for src in paper.metadata_sources:
                    await cur.execute(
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
                        (
                            paper.canonical_id,
                            src.provider,
                            src.provider_record_id,
                            src.source_url,
                            src.source_first_submitted_at,
                            src.source_updated_at,
                            src.source_publication_date,
                            src.retrieved_at,
                        ),
                    )
            await conn.commit()
        return saved_papers


def get_paper_repository(settings: Settings) -> PaperRepository:
    """Create the configured paper repository."""
    return PostgresPaperRepository(settings.database_url)
