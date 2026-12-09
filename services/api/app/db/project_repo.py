"""Repositories for project blueprints and trackable tasks."""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Protocol
from uuid import UUID, uuid4

from app.core.config import Settings
from app.core.errors import AppError
from app.projects.schemas import (
    ProjectBlueprint,
    ProjectOut,
    ProjectSummaryOut,
    ProjectTaskOut,
    ProjectTaskUpdateRequest,
    ProjectUpdateRequest,
)


class ProjectRepository(Protocol):
    """Persistence contract for student projects and milestone tasks."""

    async def create_project(
        self,
        *,
        user_id: UUID,
        paper_id: UUID,
        paper_analysis_id: UUID | None,
        blueprint: ProjectBlueprint,
    ) -> ProjectOut: ...

    async def list_projects(self, user_id: UUID) -> list[ProjectSummaryOut]: ...

    async def get_project(self, user_id: UUID, project_id: UUID) -> ProjectOut | None: ...

    async def update_project(
        self, user_id: UUID, project_id: UUID, update: ProjectUpdateRequest
    ) -> ProjectOut | None: ...

    async def update_task(
        self,
        user_id: UUID,
        project_id: UUID,
        task_id: UUID,
        update: ProjectTaskUpdateRequest,
    ) -> ProjectTaskOut | None: ...


class InMemoryProjectRepository:
    """In-memory project repository for unit tests and local dry runs."""

    def __init__(self) -> None:
        self._projects: dict[UUID, ProjectOut] = {}

    async def create_project(
        self,
        *,
        user_id: UUID,
        paper_id: UUID,
        paper_analysis_id: UUID | None,
        blueprint: ProjectBlueprint,
    ) -> ProjectOut:
        now = datetime.now(UTC)
        project_id = uuid4()
        tasks = [
            ProjectTaskOut(
                id=uuid4(),
                project_id=project_id,
                title=m.title,
                description=f"{m.description} Deliverable: {m.deliverable}",
                sequence_order=idx,
                status="todo",
                estimated_hours=m.estimated_hours,
                updated_at=now,
            )
            for idx, m in enumerate(blueprint.milestones, start=1)
        ]
        project = ProjectOut(
            id=project_id,
            user_id=user_id,
            paper_id=paper_id,
            paper_analysis_id=paper_analysis_id,
            title=blueprint.title,
            project_type=blueprint.project_type,
            status="planning",
            blueprint=blueprint,
            tasks=tasks,
            created_at=now,
            updated_at=now,
        )
        self._projects[project_id] = project
        return project

    async def list_projects(self, user_id: UUID) -> list[ProjectSummaryOut]:
        items = [p for p in self._projects.values() if p.user_id == user_id]
        items.sort(key=lambda p: p.updated_at, reverse=True)
        return [
            ProjectSummaryOut(
                id=p.id,
                paper_id=p.paper_id,
                title=p.title,
                project_type=p.project_type,
                status=p.status,
                task_count=len(p.tasks),
                done_count=sum(1 for t in p.tasks if t.status == "done"),
                updated_at=p.updated_at,
            )
            for p in items
        ]

    async def get_project(self, user_id: UUID, project_id: UUID) -> ProjectOut | None:
        proj = self._projects.get(project_id)
        if not proj or proj.user_id != user_id:
            return None
        return proj

    async def update_project(
        self, user_id: UUID, project_id: UUID, update: ProjectUpdateRequest
    ) -> ProjectOut | None:
        proj = self._projects.get(project_id)
        if not proj or proj.user_id != user_id:
            return None
        updated = proj.model_copy(
            update={
                "title": update.title if update.title is not None else proj.title,
                "status": update.status if update.status is not None else proj.status,
                "updated_at": datetime.now(UTC),
            }
        )
        self._projects[project_id] = updated
        return updated

    async def update_task(
        self,
        user_id: UUID,
        project_id: UUID,
        task_id: UUID,
        update: ProjectTaskUpdateRequest,
    ) -> ProjectTaskOut | None:
        proj = self._projects.get(project_id)
        if not proj or proj.user_id != user_id:
            return None

        now = datetime.now(UTC)
        updated_task: ProjectTaskOut | None = None
        new_tasks: list[ProjectTaskOut] = []
        for t in proj.tasks:
            if t.id == task_id:
                updated_task = t.model_copy(
                    update={
                        "status": update.status,
                        "description": (
                            update.description if update.description is not None else t.description
                        ),
                        "updated_at": now,
                    }
                )
                new_tasks.append(updated_task)
            else:
                new_tasks.append(t)

        if updated_task is None:
            return None

        self._projects[project_id] = proj.model_copy(update={"tasks": new_tasks, "updated_at": now})
        return updated_task


class PostgresProjectRepository:
    """Postgres-backed repository for projects and project_tasks."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    def _ensure_configured(self) -> None:
        if not self._database_url:
            raise AppError(
                code="DATABASE_UNCONFIGURED",
                message="Database connection is not configured.",
                status_code=503,
            )

    async def create_project(
        self,
        *,
        user_id: UUID,
        paper_id: UUID,
        paper_analysis_id: UUID | None,
        blueprint: ProjectBlueprint,
    ) -> ProjectOut:
        self._ensure_configured()
        import psycopg

        now = datetime.now(UTC)
        project_id = uuid4()
        tasks: list[ProjectTaskOut] = []

        async with (
            await psycopg.AsyncConnection.connect(
                self._database_url, prepare_threshold=None
            ) as conn,
            conn.cursor() as cur,
        ):
            await cur.execute(
                """
                insert into public.projects (
                    id, user_id, paper_id, paper_analysis_id, title, project_type,
                    status, blueprint_schema_version, blueprint_json, created_at, updated_at
                ) values (%s, %s, %s, %s, %s, %s, 'planning', %s, %s::jsonb, %s, %s)
                """,
                (
                    project_id,
                    user_id,
                    paper_id,
                    paper_analysis_id,
                    blueprint.title,
                    blueprint.project_type,
                    blueprint.blueprint_schema_version,
                    json.dumps(blueprint.model_dump(mode="json")),
                    now,
                    now,
                ),
            )
            for idx, m in enumerate(blueprint.milestones, start=1):
                task_id = uuid4()
                desc = f"{m.description} Deliverable: {m.deliverable}"
                await cur.execute(
                    """
                    insert into public.project_tasks (
                        id, project_id, title, description, sequence_order,
                        status, estimated_hours, created_at, updated_at
                    ) values (%s, %s, %s, %s, %s, 'todo', %s, %s, %s)
                    """,
                    (task_id, project_id, m.title, desc, idx, m.estimated_hours, now, now),
                )
                tasks.append(
                    ProjectTaskOut(
                        id=task_id,
                        project_id=project_id,
                        title=m.title,
                        description=desc,
                        sequence_order=idx,
                        status="todo",
                        estimated_hours=m.estimated_hours,
                        updated_at=now,
                    )
                )
            await conn.commit()

        return ProjectOut(
            id=project_id,
            user_id=user_id,
            paper_id=paper_id,
            paper_analysis_id=paper_analysis_id,
            title=blueprint.title,
            project_type=blueprint.project_type,
            status="planning",
            blueprint=blueprint,
            tasks=tasks,
            created_at=now,
            updated_at=now,
        )

    async def list_projects(self, user_id: UUID) -> list[ProjectSummaryOut]:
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
                select p.id, p.paper_id, p.title, p.project_type, p.status, p.updated_at,
                       (
                           select count(*) from public.project_tasks t
                           where t.project_id = p.id
                       ) as total,
                       (
                           select count(*) from public.project_tasks t
                           where t.project_id = p.id and t.status = 'done'
                       ) as done
                from public.projects p
                where p.user_id = %s
                order by p.updated_at desc
                """,
                (user_id,),
            )
            rows = await cur.fetchall()
            return [
                ProjectSummaryOut(
                    id=r["id"],
                    paper_id=r["paper_id"],
                    title=r["title"],
                    project_type=r["project_type"],
                    status=r["status"],
                    task_count=int(r["total"] or 0),
                    done_count=int(r["done"] or 0),
                    updated_at=r["updated_at"],
                )
                for r in rows
            ]

    async def get_project(self, user_id: UUID, project_id: UUID) -> ProjectOut | None:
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
                select id, user_id, paper_id, paper_analysis_id, title, project_type,
                       status, blueprint_json, created_at, updated_at
                from public.projects
                where id = %s and user_id = %s
                """,
                (project_id, user_id),
            )
            row = await cur.fetchone()
            if not row:
                return None

            await cur.execute(
                """
                select id, project_id, title, description, sequence_order, status,
                       estimated_hours, updated_at
                from public.project_tasks
                where project_id = %s
                order by sequence_order asc
                """,
                (project_id,),
            )
            task_rows = await cur.fetchall()
            tasks = [
                ProjectTaskOut(
                    id=tr["id"],
                    project_id=tr["project_id"],
                    title=tr["title"],
                    description=tr["description"],
                    sequence_order=int(tr["sequence_order"]),
                    status=tr["status"],
                    estimated_hours=(
                        float(tr["estimated_hours"]) if tr["estimated_hours"] is not None else None
                    ),
                    updated_at=tr["updated_at"],
                )
                for tr in task_rows
            ]

            return ProjectOut(
                id=row["id"],
                user_id=row["user_id"],
                paper_id=row["paper_id"],
                paper_analysis_id=row["paper_analysis_id"],
                title=row["title"],
                project_type=row["project_type"],
                status=row["status"],
                blueprint=ProjectBlueprint.model_validate(row["blueprint_json"]),
                tasks=tasks,
                created_at=row["created_at"],
                updated_at=row["updated_at"],
            )

    async def update_project(
        self, user_id: UUID, project_id: UUID, update: ProjectUpdateRequest
    ) -> ProjectOut | None:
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
                update public.projects
                set title = coalesce(%s, title),
                    status = coalesce(%s, status),
                    updated_at = now()
                where id = %s and user_id = %s
                """,
                (update.title, update.status, project_id, user_id),
            )
            await conn.commit()
        return await self.get_project(user_id, project_id)

    async def update_task(
        self,
        user_id: UUID,
        project_id: UUID,
        task_id: UUID,
        update: ProjectTaskUpdateRequest,
    ) -> ProjectTaskOut | None:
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
                update public.project_tasks t
                set status = %s,
                    description = coalesce(%s, t.description),
                    updated_at = now()
                from public.projects p
                where t.id = %s
                  and t.project_id = %s
                  and p.id = t.project_id
                  and p.user_id = %s
                returning t.id, t.project_id, t.title, t.description,
                          t.sequence_order, t.status, t.estimated_hours, t.updated_at
                """,
                (update.status, update.description, task_id, project_id, user_id),
            )
            row = await cur.fetchone()
            await conn.commit()
            if not row:
                return None
            return ProjectTaskOut(
                id=row["id"],
                project_id=row["project_id"],
                title=row["title"],
                description=row["description"],
                sequence_order=int(row["sequence_order"]),
                status=row["status"],
                estimated_hours=(
                    float(row["estimated_hours"]) if row["estimated_hours"] is not None else None
                ),
                updated_at=row["updated_at"],
            )


def get_project_repository(settings: Settings) -> ProjectRepository:
    """Create the configured project repository."""
    return PostgresProjectRepository(settings.database_url)
