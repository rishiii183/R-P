"""Repositories for paper analyses (cached by content hash) and async jobs."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any, Protocol
from uuid import UUID, uuid4

from app.core.config import Settings
from app.core.errors import AppError
from app.paper_analysis.schemas import JobStatus, JobStatusResponse, PaperAnalysisResult


class AnalysisRepository(Protocol):
    """Persistence contract for paper analyses and job records."""

    async def create_job(
        self, *, user_id: UUID, job_type: str, payload: dict[str, Any]
    ) -> JobStatusResponse: ...

    async def update_job(
        self,
        job_id: UUID,
        *,
        status: JobStatus,
        progress_stage: str,
        result_reference: UUID | None = None,
        error_message: str | None = None,
    ) -> None: ...

    async def get_job(self, user_id: UUID, job_id: UUID) -> JobStatusResponse | None: ...

    async def get_latest_analysis(self, paper_id: UUID) -> PaperAnalysisResult | None: ...

    async def get_cached_analysis(
        self, paper_id: UUID, content_hash: str, schema_version: str
    ) -> PaperAnalysisResult | None: ...

    async def save_analysis(self, analysis: PaperAnalysisResult) -> PaperAnalysisResult: ...


class InMemoryAnalysisRepository:
    """In-memory repository for unit tests and local runs without Postgres."""

    def __init__(self) -> None:
        self._jobs: dict[UUID, tuple[UUID, JobStatusResponse]] = {}
        self._analyses: dict[UUID, list[PaperAnalysisResult]] = {}

    async def create_job(
        self, *, user_id: UUID, job_type: str, payload: dict[str, Any]
    ) -> JobStatusResponse:
        _ = payload
        now = datetime.now(UTC)
        job = JobStatusResponse(
            job_id=uuid4(),
            job_type=job_type,
            status="queued",
            progress_stage="queued",
            attempt=1,
            created_at=now,
            updated_at=now,
        )
        self._jobs[job.job_id] = (user_id, job)
        return job

    async def update_job(
        self,
        job_id: UUID,
        *,
        status: JobStatus,
        progress_stage: str,
        result_reference: UUID | None = None,
        error_message: str | None = None,
    ) -> None:
        entry = self._jobs.get(job_id)
        if not entry:
            return
        owner_id, job = entry
        self._jobs[job_id] = (
            owner_id,
            job.model_copy(
                update={
                    "status": status,
                    "progress_stage": progress_stage,
                    "result_reference": result_reference or job.result_reference,
                    "error_message": error_message,
                    "updated_at": datetime.now(UTC),
                }
            ),
        )

    async def get_job(self, user_id: UUID, job_id: UUID) -> JobStatusResponse | None:
        entry = self._jobs.get(job_id)
        if not entry or entry[0] != user_id:
            return None
        return entry[1]

    async def get_latest_analysis(self, paper_id: UUID) -> PaperAnalysisResult | None:
        items = self._analyses.get(paper_id, [])
        return items[-1] if items else None

    async def get_cached_analysis(
        self, paper_id: UUID, content_hash: str, schema_version: str
    ) -> PaperAnalysisResult | None:
        for item in reversed(self._analyses.get(paper_id, [])):
            if (
                item.source_content_hash == content_hash
                and item.analysis_schema_version == schema_version
            ):
                return item
        return None

    async def save_analysis(self, analysis: PaperAnalysisResult) -> PaperAnalysisResult:
        self._analyses.setdefault(analysis.paper_id, []).append(analysis)
        return analysis


class PostgresAnalysisRepository:
    """Postgres-backed repository for paper analyses and jobs."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def _ensure_configured(self) -> None:
        if not self._database_url:
            raise AppError(
                code="DATABASE_UNCONFIGURED",
                message="Database connection is not configured.",
                status_code=503,
            )

    async def create_job(
        self, *, user_id: UUID, job_type: str, payload: dict[str, Any]
    ) -> JobStatusResponse:
        self._ensure_configured()
        import psycopg

        job_id = uuid4()
        now = datetime.now(UTC)
        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                """
                insert into public.jobs (id, user_id, job_type, status, payload, created_at)
                values (%s, %s, %s, 'queued', %s::jsonb, %s)
                """,
                (job_id, user_id, job_type, json.dumps(payload, default=str), now),
            )
            await conn.commit()

        return JobStatusResponse(
            job_id=job_id,
            job_type=job_type,
            status="queued",
            progress_stage="queued",
            attempt=1,
            created_at=now,
            updated_at=now,
        )

    async def update_job(
        self,
        job_id: UUID,
        *,
        status: JobStatus,
        progress_stage: str,
        result_reference: UUID | None = None,
        error_message: str | None = None,
    ) -> None:
        self._ensure_configured()
        _ = progress_stage
        import psycopg

        finished = datetime.now(UTC) if status in ("succeeded", "failed", "cancelled") else None
        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                """
                update public.jobs
                set status = %s,
                    result_reference = coalesce(%s, result_reference),
                    last_error_summary = %s,
                    finished_at = coalesce(%s, finished_at)
                where id = %s
                """,
                (status, result_reference, error_message, finished, job_id),
            )
            await conn.commit()

    async def get_job(self, user_id: UUID, job_id: UUID) -> JobStatusResponse | None:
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
                select id as job_id, job_type, status, attempt_count as attempt,
                       result_reference, last_error_summary as error_message,
                       created_at, coalesce(finished_at, started_at, created_at) as updated_at
                from public.jobs
                where id = %s and user_id = %s
                """,
                (job_id, user_id),
            )
            row = await cur.fetchone()
            if not row:
                return None
            return JobStatusResponse(
                job_id=row["job_id"],
                job_type=row["job_type"],
                status=row["status"],
                progress_stage=row["status"],
                attempt=int(row["attempt"] or 1),
                result_reference=row["result_reference"],
                error_message=row["error_message"],
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    async def get_latest_analysis(self, paper_id: UUID) -> PaperAnalysisResult | None:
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
                select analysis_json
                from public.paper_analyses
                where paper_id = %s
                order by created_at desc
                limit 1
                """,
                (paper_id,),
            )
            row = await cur.fetchone()
            if not row:
                return None
            return PaperAnalysisResult.model_validate(row["analysis_json"])

    async def get_cached_analysis(
        self, paper_id: UUID, content_hash: str, schema_version: str
    ) -> PaperAnalysisResult | None:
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
                select analysis_json
                from public.paper_analyses
                where paper_id = %s
                  and source_content_hash = %s
                  and analysis_schema_version = %s
                order by created_at desc
                limit 1
                """,
                (paper_id, content_hash, schema_version),
            )
            row = await cur.fetchone()
            if not row:
                return None
            return PaperAnalysisResult.model_validate(row["analysis_json"])

    async def save_analysis(self, analysis: PaperAnalysisResult) -> PaperAnalysisResult:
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
                insert into public.paper_analyses (
                    id, paper_id, source_content_hash, analysis_schema_version,
                    analysis_json, evidence_map, model_provider, model_name, created_at
                ) values (%s, %s, %s, %s, %s::jsonb, %s::jsonb, %s, %s, %s)
                """,
                (
                    analysis.analysis_id,
                    analysis.paper_id,
                    analysis.source_content_hash,
                    analysis.analysis_schema_version,
                    json.dumps(analysis.model_dump(mode="json")),
                    json.dumps([e.model_dump(mode="json") for e in analysis.evidence_map]),
                    analysis.model_provider,
                    analysis.model_name,
                    analysis.created_at,
                ),
            )
            await conn.commit()
        return analysis


def get_analysis_repository(settings: Settings) -> AnalysisRepository:
    """Create the configured analysis/job repository."""
    return PostgresAnalysisRepository(settings.database_url)
