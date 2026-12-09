"""Repository for recommendation runs, ranked results, saved papers, and feedback."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from app.core.config import Settings
from app.core.errors import AppError
from app.providers.models import CanonicalPaper, ProviderName
from app.recommendation.schemas import (
    BuildabilitySignals,
    DateWindow,
    PaperFeedbackOut,
    PaperFeedbackRequest,
    RecommendationRunSummary,
    RecommendedPaperOut,
    RunStatus,
)


class RecommendationRepository(Protocol):
    """Persistence contract for recommendation runs, saved papers, and feedback."""

    async def create_run(
        self,
        *,
        user_id: UUID,
        profile_snapshot: dict[str, Any],
        preferences_snapshot: dict[str, Any],
        query_plan: list[dict[str, Any]],
        date_window: DateWindow,
    ) -> RecommendationRunSummary: ...

    async def update_run_status(
        self,
        run_id: UUID,
        *,
        status: RunStatus,
        progress_stage: str,
        sources_used: list[ProviderName] | None = None,
        sources_unavailable: list[ProviderName] | None = None,
        recommendation_count: int | None = None,
        error_message: str | None = None,
    ) -> None: ...

    async def save_results(self, run_id: UUID, results: list[RecommendedPaperOut]) -> None: ...

    async def get_run(self, user_id: UUID, run_id: UUID) -> RecommendationRunSummary | None: ...

    async def list_runs(self, user_id: UUID) -> list[RecommendationRunSummary]: ...

    async def get_run_results(
        self, user_id: UUID, run_id: UUID
    ) -> list[RecommendedPaperOut] | None: ...

    async def save_paper(self, user_id: UUID, paper: CanonicalPaper) -> None: ...

    async def unsave_paper(self, user_id: UUID, paper_id: UUID) -> None: ...

    async def list_saved_papers(self, user_id: UUID) -> list[CanonicalPaper]: ...

    async def add_feedback(
        self, user_id: UUID, paper_id: UUID, feedback: PaperFeedbackRequest
    ) -> PaperFeedbackOut: ...


class InMemoryRecommendationRepository:
    """In-memory repository for unit tests and local runs without Postgres."""

    def __init__(self) -> None:
        self._runs: dict[UUID, tuple[UUID, RecommendationRunSummary]] = {}
        self._results: dict[UUID, list[RecommendedPaperOut]] = {}
        self._saved: dict[UUID, dict[UUID, CanonicalPaper]] = {}
        self._feedback: list[PaperFeedbackOut] = []

    async def create_run(
        self,
        *,
        user_id: UUID,
        profile_snapshot: dict[str, Any],
        preferences_snapshot: dict[str, Any],
        query_plan: list[dict[str, Any]],
        date_window: DateWindow,
    ) -> RecommendationRunSummary:
        _ = (profile_snapshot, preferences_snapshot, query_plan)
        run_id = uuid4()
        summary = RecommendationRunSummary(
            run_id=run_id,
            status="queued",
            progress_stage="queued",
            date_window=date_window,
            created_at=datetime.now(UTC),
        )
        self._runs[run_id] = (user_id, summary)
        self._results[run_id] = []
        return summary

    async def update_run_status(
        self,
        run_id: UUID,
        *,
        status: RunStatus,
        progress_stage: str,
        sources_used: list[ProviderName] | None = None,
        sources_unavailable: list[ProviderName] | None = None,
        recommendation_count: int | None = None,
        error_message: str | None = None,
    ) -> None:
        entry = self._runs.get(run_id)
        if not entry:
            return
        owner_id, summary = entry
        completed_at = datetime.now(UTC) if status in ("succeeded", "failed", "cancelled") else None
        updated = summary.model_copy(
            update={
                "status": status,
                "progress_stage": progress_stage,
                "sources_used": sources_used if sources_used is not None else summary.sources_used,
                "sources_unavailable": (
                    sources_unavailable
                    if sources_unavailable is not None
                    else summary.sources_unavailable
                ),
                "recommendation_count": (
                    recommendation_count
                    if recommendation_count is not None
                    else summary.recommendation_count
                ),
                "error_message": error_message,
                "completed_at": completed_at or summary.completed_at,
            }
        )
        self._runs[run_id] = (owner_id, updated)

    async def save_results(self, run_id: UUID, results: list[RecommendedPaperOut]) -> None:
        self._results[run_id] = list(results)

    async def get_run(self, user_id: UUID, run_id: UUID) -> RecommendationRunSummary | None:
        entry = self._runs.get(run_id)
        if not entry or entry[0] != user_id:
            return None
        return entry[1]

    async def list_runs(self, user_id: UUID) -> list[RecommendationRunSummary]:
        items = [summary for owner, summary in self._runs.values() if owner == user_id]
        items.sort(key=lambda r: r.created_at, reverse=True)
        return items

    async def get_run_results(
        self, user_id: UUID, run_id: UUID
    ) -> list[RecommendedPaperOut] | None:
        entry = self._runs.get(run_id)
        if not entry or entry[0] != user_id:
            return None
        return list(self._results.get(run_id, []))

    async def save_paper(self, user_id: UUID, paper: CanonicalPaper) -> None:
        self._saved.setdefault(user_id, {})[paper.canonical_id] = paper

    async def unsave_paper(self, user_id: UUID, paper_id: UUID) -> None:
        if user_id in self._saved:
            self._saved[user_id].pop(paper_id, None)

    async def list_saved_papers(self, user_id: UUID) -> list[CanonicalPaper]:
        return list(self._saved.get(user_id, {}).values())

    async def add_feedback(
        self, user_id: UUID, paper_id: UUID, feedback: PaperFeedbackRequest
    ) -> PaperFeedbackOut:
        record = PaperFeedbackOut(
            paper_id=paper_id,
            user_id=user_id,
            created_at=datetime.now(UTC),
            **feedback.model_dump(),
        )
        self._feedback.append(record)
        return record


class PostgresRecommendationRepository:
    """Postgres-backed repository for recommendation runs and saved papers."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def _ensure_configured(self) -> None:
        if not self._database_url:
            raise AppError(
                code="DATABASE_UNCONFIGURED",
                message="Database connection is not configured.",
                status_code=503,
            )

    async def create_run(
        self,
        *,
        user_id: UUID,
        profile_snapshot: dict[str, Any],
        preferences_snapshot: dict[str, Any],
        query_plan: list[dict[str, Any]],
        date_window: DateWindow,
    ) -> RecommendationRunSummary:
        self._ensure_configured()
        import psycopg
        from psycopg.rows import dict_row

        run_id = uuid4()
        now = datetime.now(UTC)
        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, row_factory=dict_row, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                """
                insert into public.recommendation_runs (
                    id, user_id, profile_snapshot, preferences_snapshot,
                    query_plan, date_window_start, date_window_end, status, created_at
                ) values (%s, %s, %s::jsonb, %s::jsonb, %s::jsonb, %s, %s, 'queued', %s)
                """,
                (
                    run_id,
                    user_id,
                    json.dumps(profile_snapshot, default=str),
                    json.dumps(preferences_snapshot, default=str),
                    json.dumps(query_plan, default=str),
                    date_window.from_date,
                    date_window.to_date,
                    now,
                ),
            )
            await conn.commit()

        return RecommendationRunSummary(
            run_id=run_id,
            status="queued",
            progress_stage="queued",
            date_window=date_window,
            created_at=now,
        )

    async def update_run_status(
        self,
        run_id: UUID,
        *,
        status: RunStatus,
        progress_stage: str,
        sources_used: list[ProviderName] | None = None,
        sources_unavailable: list[ProviderName] | None = None,
        recommendation_count: int | None = None,
        error_message: str | None = None,
    ) -> None:
        self._ensure_configured()
        _ = (progress_stage, recommendation_count, error_message)
        import psycopg

        completed_at = datetime.now(UTC) if status in ("succeeded", "failed", "cancelled") else None
        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                """
                update public.recommendation_runs
                set status = %s,
                    sources_used = coalesce(%s, sources_used),
                    sources_unavailable = coalesce(%s, sources_unavailable),
                    completed_at = coalesce(%s, completed_at)
                where id = %s
                """,
                (status, sources_used, sources_unavailable, completed_at, run_id),
            )
            await conn.commit()

    async def save_results(self, run_id: UUID, results: list[RecommendedPaperOut]) -> None:
        self._ensure_configured()
        import psycopg

        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            for item in results:
                buildability_payload = {
                    **item.buildability.model_dump(),
                    "_meta": {
                        "student_readiness_tier": item.student_readiness_tier,
                        "paper_complexity_tier": item.paper_complexity_tier,
                        "paper_genre": item.paper_genre,
                        "vocabulary_primer": [v.model_dump() for v in item.vocabulary_primer],
                        "important_caveat": item.important_caveat,
                    },
                }
                await cur.execute(
                    """
                    insert into public.recommendations (
                        run_id, paper_id, rank_position, score_breakdown,
                        fit_label, difficulty_estimate, why_recommended,
                        skill_gaps, buildability
                    ) values (%s, %s, %s, %s::jsonb, %s, %s, %s::jsonb, %s::jsonb, %s::jsonb)
                    """,
                    (
                        run_id,
                        item.paper.canonical_id,
                        item.rank_position,
                        json.dumps(item.score_breakdown.model_dump()),
                        item.fit_label,
                        item.difficulty_estimate,
                        json.dumps(item.why_recommended),
                        json.dumps([g.model_dump() for g in item.skill_gaps]),
                        json.dumps(buildability_payload),
                    ),
                )
            await conn.commit()

    async def get_run(self, user_id: UUID, run_id: UUID) -> RecommendationRunSummary | None:
        self._ensure_configured()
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
                select r.id as run_id, r.status, r.sources_used, r.sources_unavailable,
                       r.date_window_start, r.date_window_end, r.created_at, r.completed_at,
                       (
                           select count(*) from public.recommendations rec
                           where rec.run_id = r.id
                       ) as cnt
                from public.recommendation_runs r
                where r.id = %s and r.user_id = %s
                """,
                (run_id, user_id),
            )
            row = await cur.fetchone()
            if not row:
                return None
            return RecommendationRunSummary(
                run_id=row["run_id"],
                status=row["status"],
                progress_stage=row["status"],
                sources_used=list(row["sources_used"] or []),
                sources_unavailable=list(row["sources_unavailable"] or []),
                date_window=DateWindow(
                    from_date=row["date_window_start"],
                    to_date=row["date_window_end"],
                ),
                recommendation_count=int(row["cnt"] or 0),
                created_at=row["created_at"],
                completed_at=row["completed_at"],
            )

    async def list_runs(self, user_id: UUID) -> list[RecommendationRunSummary]:
        self._ensure_configured()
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
                select r.id as run_id, r.status, r.sources_used, r.sources_unavailable,
                       r.date_window_start, r.date_window_end, r.created_at, r.completed_at,
                       (
                           select count(*) from public.recommendations rec
                           where rec.run_id = r.id
                       ) as cnt
                from public.recommendation_runs r
                where r.user_id = %s
                order by r.created_at desc
                limit 20
                """,
                (user_id,),
            )
            rows = await cur.fetchall()
            return [
                RecommendationRunSummary(
                    run_id=row["run_id"],
                    status=row["status"],
                    progress_stage=row["status"],
                    sources_used=list(row["sources_used"] or []),
                    sources_unavailable=list(row["sources_unavailable"] or []),
                    date_window=DateWindow(
                        from_date=row["date_window_start"],
                        to_date=row["date_window_end"],
                    ),
                    recommendation_count=int(row["cnt"] or 0),
                    created_at=row["created_at"],
                    completed_at=row["completed_at"],
                )
                for row in rows
            ]

    async def get_run_results(
        self, user_id: UUID, run_id: UUID
    ) -> list[RecommendedPaperOut] | None:
        self._ensure_configured()
        import psycopg
        from psycopg.rows import dict_row

        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, row_factory=dict_row, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                "select 1 from public.recommendation_runs where id = %s and user_id = %s",
                (run_id, user_id),
            )
            if not await cur.fetchone():
                return None

            await cur.execute(
                """
                select rec.rank_position, rec.score_breakdown, rec.fit_label,
                       rec.difficulty_estimate, rec.why_recommended, rec.skill_gaps,
                       rec.buildability,
                       p.id as canonical_id, p.normalized_title, p.title, p.abstract, p.doi,
                       p.publisher_publication_date, p.publication_year,
                       p.first_submitted_at, p.repository_updated_at, p.venue,
                       p.publication_type, p.is_preprint, p.language_code,
                       p.open_access_status, p.landing_page_url, p.oa_pdf_url,
                       p.metadata_confidence, p.created_at as indexed_at
                from public.recommendations rec
                join public.papers p on p.id = rec.paper_id
                where rec.run_id = %s
                order by rec.rank_position asc
                """,
                (run_id,),
            )
            rows = await cur.fetchall()
            results: list[RecommendedPaperOut] = []
            for row in rows:
                await cur.execute(
                    """
                    select author_name from public.paper_authors
                    where paper_id = %s
                    order by author_order asc
                    """,
                    (row["canonical_id"],),
                )
                authors = [str(a["author_name"]) for a in await cur.fetchall()]
                paper = CanonicalPaper.model_validate(
                    {
                        "canonical_id": row["canonical_id"],
                        "normalized_title": row["normalized_title"],
                        "title": row["title"],
                        "abstract": row["abstract"],
                        "authors": authors,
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
                raw_build = dict(row["buildability"] or {})
                meta = raw_build.pop("_meta", {}) if isinstance(raw_build, dict) else {}
                results.append(
                    RecommendedPaperOut(
                        rank_position=int(row["rank_position"]),
                        paper=paper,
                        score_breakdown=row["score_breakdown"],
                        fit_label=row["fit_label"],
                        difficulty_estimate=row["difficulty_estimate"],
                        student_readiness_tier=int(meta.get("student_readiness_tier", 2)),
                        paper_complexity_tier=int(meta.get("paper_complexity_tier", 2)),
                        paper_genre=meta.get("paper_genre", "general"),
                        vocabulary_primer=meta.get("vocabulary_primer", []),
                        why_recommended=row["why_recommended"],
                        skill_gaps=row["skill_gaps"],
                        buildability=BuildabilitySignals.model_validate(raw_build),
                        important_caveat=str(
                            meta.get(
                                "important_caveat",
                                "Verify dataset and setup details in the source paper.",
                            )
                        ),
                    )
                )
            return results

    async def save_paper(self, user_id: UUID, paper: CanonicalPaper) -> None:
        self._ensure_configured()
        import psycopg

        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                """
                insert into public.saved_papers (user_id, paper_id)
                values (%s, %s)
                on conflict (user_id, paper_id) do nothing
                """,
                (user_id, paper.canonical_id),
            )
            await conn.commit()

    async def unsave_paper(self, user_id: UUID, paper_id: UUID) -> None:
        self._ensure_configured()
        import psycopg

        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                "delete from public.saved_papers where user_id = %s and paper_id = %s",
                (user_id, paper_id),
            )
            await conn.commit()

    async def list_saved_papers(self, user_id: UUID) -> list[CanonicalPaper]:
        self._ensure_configured()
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
                select p.id as canonical_id, p.normalized_title, p.title, p.abstract, p.doi,
                       p.publisher_publication_date, p.publication_year,
                       p.first_submitted_at, p.repository_updated_at, p.venue,
                       p.publication_type, p.is_preprint, p.language_code,
                       p.open_access_status, p.landing_page_url, p.oa_pdf_url,
                       p.metadata_confidence, p.created_at as indexed_at
                from public.saved_papers s
                join public.papers p on p.id = s.paper_id
                where s.user_id = %s
                order by s.created_at desc
                """,
                (user_id,),
            )
            rows = await cur.fetchall()
            return [CanonicalPaper.model_validate(r) for r in rows]

    async def add_feedback(
        self, user_id: UUID, paper_id: UUID, feedback: PaperFeedbackRequest
    ) -> PaperFeedbackOut:
        return PaperFeedbackOut(
            paper_id=paper_id,
            user_id=user_id,
            created_at=datetime.now(UTC),
            **feedback.model_dump(),
        )


def get_recommendation_repository(settings: Settings) -> RecommendationRepository:
    """Create the configured recommendation repository."""
    return PostgresRecommendationRepository(settings.database_url)
