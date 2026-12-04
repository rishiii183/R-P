"""Profile repository protocol, Postgres implementation, and in-memory test implementation."""

from __future__ import annotations

import json
from typing import Protocol
from uuid import UUID

import psycopg
from psycopg.rows import dict_row

from app.api.v1.schemas import (
    InterestItem,
    MeResponse,
    PreferencesUpdateRequest,
    ProfileOut,
    ProfileUpdateRequest,
    SkillItem,
)
from app.core.config import Settings
from app.core.errors import AppError


class ProfileRepository(Protocol):
    """Persistence contract for user-owned profile, skills, interests, and preferences."""

    async def get_me(self, user_id: UUID, email: str | None = None) -> MeResponse: ...

    async def upsert_profile(
        self, user_id: UUID, data: ProfileUpdateRequest
    ) -> ProfileOut: ...

    async def replace_skills(
        self, user_id: UUID, skills: list[SkillItem]
    ) -> list[SkillItem]: ...

    async def replace_interests(
        self, user_id: UUID, interests: list[InterestItem]
    ) -> list[InterestItem]: ...

    async def upsert_preferences(
        self, user_id: UUID, data: PreferencesUpdateRequest
    ) -> PreferencesUpdateRequest: ...

    async def delete_me(self, user_id: UUID) -> None: ...


def _is_onboarding_complete(
    profile: ProfileOut | None,
    skills: list[SkillItem],
    interests: list[InterestItem],
    preferences: PreferencesUpdateRequest | None,
) -> bool:
    return bool(profile and skills and interests and preferences)


class InMemoryProfileRepository:
    """Thread-unsafe in-memory repository for unit tests."""

    def __init__(self) -> None:
        self._profiles: dict[UUID, ProfileOut] = {}
        self._skills: dict[UUID, list[SkillItem]] = {}
        self._interests: dict[UUID, list[InterestItem]] = {}
        self._preferences: dict[UUID, PreferencesUpdateRequest] = {}

    async def get_me(self, user_id: UUID, email: str | None = None) -> MeResponse:
        profile = self._profiles.get(user_id)
        skills = list(self._skills.get(user_id, []))
        interests = list(self._interests.get(user_id, []))
        preferences = self._preferences.get(user_id)
        return MeResponse(
            user_id=user_id,
            email=email,
            profile=profile,
            skills=skills,
            interests=interests,
            preferences=preferences,
            onboarding_complete=_is_onboarding_complete(profile, skills, interests, preferences),
        )

    async def upsert_profile(self, user_id: UUID, data: ProfileUpdateRequest) -> ProfileOut:
        profile = ProfileOut(user_id=user_id, **data.model_dump())
        self._profiles[user_id] = profile
        return profile

    async def replace_skills(self, user_id: UUID, skills: list[SkillItem]) -> list[SkillItem]:
        deduped: dict[str, SkillItem] = {}
        for item in skills:
            deduped[item.name.strip().lower()] = item
        result = list(deduped.values())
        self._skills[user_id] = result
        return result

    async def replace_interests(
        self, user_id: UUID, interests: list[InterestItem]
    ) -> list[InterestItem]:
        self._interests[user_id] = list(interests)
        return list(interests)

    async def upsert_preferences(
        self, user_id: UUID, data: PreferencesUpdateRequest
    ) -> PreferencesUpdateRequest:
        self._preferences[user_id] = data
        return data

    async def delete_me(self, user_id: UUID) -> None:
        self._profiles.pop(user_id, None)
        self._skills.pop(user_id, None)
        self._interests.pop(user_id, None)
        self._preferences.pop(user_id, None)


class PostgresProfileRepository:
    """Postgres-backed profile repository using DATABASE_URL."""

    def __init__(self, database_url: str) -> None:
        self._database_url = database_url

    async def _connect(self) -> psycopg.AsyncConnection[dict[str, object]]:
        if not self._database_url:
            raise AppError(
                code="DATABASE_UNCONFIGURED",
                message="Database connection is not configured.",
                status_code=503,
            )
        return await psycopg.AsyncConnection.connect(
            self._database_url,
            row_factory=dict_row,
        )

    async def get_me(self, user_id: UUID, email: str | None = None) -> MeResponse:
        async with await self._connect() as conn, conn.cursor() as cur:
                await cur.execute(
                    """
                    select user_id, display_name, degree_name, branch_name,
                           institution_name, academic_year, domain_knowledge_level, profile_notes
                    from public.student_profiles
                    where user_id = %s
                    """,
                    (user_id,),
                )
                prof_row = await cur.fetchone()
                profile = ProfileOut.model_validate(prof_row) if prof_row else None

                await cur.execute(
                    """
                    select skill_name as name, skill_category as category, proficiency
                    from public.profile_skills
                    where user_id = %s
                    order by created_at asc
                    """,
                    (user_id,),
                )
                skills = [SkillItem.model_validate(r) for r in await cur.fetchall()]

                await cur.execute(
                    """
                    select domain_key as domain, topic_text as topic, priority
                    from public.profile_interests
                    where user_id = %s
                    order by priority asc, created_at asc
                    """,
                    (user_id,),
                )
                interests = [InterestItem.model_validate(r) for r in await cur.fetchall()]

                await cur.execute(
                    """
                    select publication_window_years, project_types, hours_per_week,
                           duration_weeks, team_preference, budget_preference,
                           hardware_constraints, include_preprints
                    from public.student_preferences
                    where user_id = %s
                    """,
                    (user_id,),
                )
                pref_row = await cur.fetchone()
                preferences: PreferencesUpdateRequest | None = None
                if pref_row:
                    preferences = PreferencesUpdateRequest.model_validate(
                        {
                            "publication_window_years": pref_row["publication_window_years"],
                            "project_types": pref_row["project_types"] or [],
                            "hours_per_week": pref_row["hours_per_week"],
                            "duration_weeks": pref_row["duration_weeks"],
                            "team_preference": pref_row["team_preference"],
                            "budget_preference": pref_row["budget_preference"],
                            "hardware_constraints": pref_row.get("hardware_constraints") or {},
                            "include_preprints": pref_row["include_preprints"],
                        }
                    )

        return MeResponse(
            user_id=user_id,
            email=email,
            profile=profile,
            skills=skills,
            interests=interests,
            preferences=preferences,
            onboarding_complete=_is_onboarding_complete(profile, skills, interests, preferences),
        )

    async def upsert_profile(self, user_id: UUID, data: ProfileUpdateRequest) -> ProfileOut:
        async with await self._connect() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    insert into public.student_profiles (
                        user_id, display_name, degree_name, branch_name,
                        institution_name, academic_year, domain_knowledge_level, profile_notes
                    ) values (%s, %s, %s, %s, %s, %s, %s, %s)
                    on conflict (user_id) do update set
                        display_name = excluded.display_name,
                        degree_name = excluded.degree_name,
                        branch_name = excluded.branch_name,
                        institution_name = excluded.institution_name,
                        academic_year = excluded.academic_year,
                        domain_knowledge_level = excluded.domain_knowledge_level,
                        profile_notes = excluded.profile_notes,
                        updated_at = now()
                    """,
                    (
                        user_id,
                        data.display_name,
                        data.degree_name,
                        data.branch_name,
                        data.institution_name,
                        data.academic_year,
                        data.domain_knowledge_level,
                        data.profile_notes,
                    ),
                )
            await conn.commit()
        return ProfileOut(user_id=user_id, **data.model_dump())

    async def replace_skills(self, user_id: UUID, skills: list[SkillItem]) -> list[SkillItem]:
        deduped: dict[str, SkillItem] = {}
        for item in skills:
            deduped[item.name.strip().lower()] = item
        unique_skills = list(deduped.values())

        async with await self._connect() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "delete from public.profile_skills where user_id = %s",
                    (user_id,),
                )
                for item in unique_skills:
                    await cur.execute(
                        """
                        insert into public.profile_skills (
                            user_id, skill_name, normalized_skill_name, skill_category, proficiency
                        ) values (%s, %s, %s, %s, %s)
                        """,
                        (
                            user_id,
                            item.name.strip(),
                            item.name.strip().lower(),
                            item.category,
                            item.proficiency,
                        ),
                    )
            await conn.commit()
        return unique_skills

    async def replace_interests(
        self, user_id: UUID, interests: list[InterestItem]
    ) -> list[InterestItem]:
        async with await self._connect() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    "delete from public.profile_interests where user_id = %s",
                    (user_id,),
                )
                for item in interests:
                    await cur.execute(
                        """
                        insert into public.profile_interests (
                            user_id, domain_key, topic_text, priority
                        ) values (%s, %s, %s, %s)
                        """,
                        (user_id, item.domain.strip(), item.topic.strip(), item.priority),
                    )
            await conn.commit()
        return interests

    async def upsert_preferences(
        self, user_id: UUID, data: PreferencesUpdateRequest
    ) -> PreferencesUpdateRequest:
        async with await self._connect() as conn:
            async with conn.cursor() as cur:
                await cur.execute(
                    """
                    insert into public.student_preferences (
                        user_id, publication_window_years, project_types, hours_per_week,
                        duration_weeks, team_preference, budget_preference,
                        hardware_constraints, include_preprints
                    ) values (%s, %s, %s, %s, %s, %s, %s, %s::jsonb, %s)
                    on conflict (user_id) do update set
                        publication_window_years = excluded.publication_window_years,
                        project_types = excluded.project_types,
                        hours_per_week = excluded.hours_per_week,
                        duration_weeks = excluded.duration_weeks,
                        team_preference = excluded.team_preference,
                        budget_preference = excluded.budget_preference,
                        hardware_constraints = excluded.hardware_constraints,
                        include_preprints = excluded.include_preprints,
                        updated_at = now()
                    """,
                    (
                        user_id,
                        data.publication_window_years,
                        data.project_types,
                        data.hours_per_week,
                        data.duration_weeks,
                        data.team_preference,
                        data.budget_preference,
                        json.dumps(data.hardware_constraints.model_dump()),
                        data.include_preprints,
                    ),
                )
            await conn.commit()
        return data

    async def delete_me(self, user_id: UUID) -> None:
        async with await self._connect() as conn:
            async with conn.cursor() as cur:
                await cur.execute("delete from public.saved_papers where user_id = %s", (user_id,))
                await cur.execute("delete from public.projects where user_id = %s", (user_id,))
                await cur.execute(
                    "delete from public.recommendation_runs where user_id = %s", (user_id,)
                )
                await cur.execute("delete from public.jobs where user_id = %s", (user_id,))
                await cur.execute(
                    "delete from public.student_preferences where user_id = %s", (user_id,)
                )
                await cur.execute(
                    "delete from public.profile_interests where user_id = %s", (user_id,)
                )
                await cur.execute(
                    "delete from public.profile_skills where user_id = %s", (user_id,)
                )
                await cur.execute(
                    "delete from public.student_profiles where user_id = %s", (user_id,)
                )
            await conn.commit()


def get_profile_repository(settings: Settings) -> ProfileRepository:
    """Create the configured profile repository."""
    return PostgresProfileRepository(settings.database_url)
