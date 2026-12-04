# 08 — Data Model and Database Design

## 1. Database principles

- Use UUID primary keys for application-owned records.
- Keep provider identifiers in dedicated columns or a source-identifier table.
- Keep raw provider responses separate from normalized fields.
- Store publication, submission, update and ingestion dates separately.
- Snapshot the profile used for each recommendation run so old results remain explainable.
- Make all user-owned tables protected by Row Level Security (RLS).
- Store AI output as versioned JSONB validated against application schemas.

## 2. Entity relationship overview

```mermaid
erDiagram
    AUTH_USERS ||--|| STUDENT_PROFILES : owns
    STUDENT_PROFILES ||--o{ PROFILE_SKILLS : has
    STUDENT_PROFILES ||--o{ PROFILE_INTERESTS : has
    STUDENT_PROFILES ||--o{ RECOMMENDATION_RUNS : requests
    RECOMMENDATION_RUNS ||--o{ RECOMMENDATIONS : contains
    PAPERS ||--o{ PAPER_SOURCE_RECORDS : indexed_by
    PAPERS ||--o{ PAPER_AUTHORS : authored_by
    PAPERS ||--o{ PAPER_ANALYSES : analysed_as
    PAPERS ||--o{ SAVED_PAPERS : saved_by
    AUTH_USERS ||--o{ SAVED_PAPERS : owns
    PAPERS ||--o{ PROJECTS : inspires
    AUTH_USERS ||--o{ PROJECTS : owns
    PROJECTS ||--o{ PROJECT_TASKS : contains
    AUTH_USERS ||--o{ JOBS : starts
```

## 3. Main tables

### `student_profiles`

- `user_id` UUID primary key referencing `auth.users(id)`.
- `display_name` text nullable.
- `degree_name` text.
- `branch_name` text.
- `institution_name` text nullable.
- `academic_year` smallint or controlled text.
- `domain_knowledge_level` enum/text.
- `profile_notes` text nullable.
- `created_at`, `updated_at` timestamptz.

### `profile_skills`

- `id` UUID primary key.
- `user_id` UUID foreign key.
- `skill_name` text.
- `skill_category` text.
- `proficiency` enum: `learning`, `basic`, `comfortable`, `advanced`.
- `created_at`, `updated_at`.
- Unique (`user_id`, normalized skill name).

### `profile_interests`

- `id` UUID primary key.
- `user_id` UUID foreign key.
- `domain_key` text.
- `topic_text` text.
- `priority` smallint default 3.
- `created_at` timestamptz.

### `student_preferences`

- `user_id` UUID primary key.
- `publication_window_years` smallint default 2.
- `publication_from_date` date nullable.
- `publication_to_date` date nullable.
- `project_types` text array.
- `hours_per_week` numeric nullable.
- `duration_weeks` smallint nullable.
- `team_preference` text.
- `budget_preference` text.
- `hardware_constraints` JSONB default `{}`.
- `include_preprints` boolean default true.
- `created_at`, `updated_at`.

### `papers`

Canonical academic work record:

- `id` UUID primary key.
- `normalized_title` text.
- `title` text not null.
- `abstract` text nullable.
- `doi` text nullable unique where non-null.
- `publisher_publication_date` date nullable.
- `publication_year` smallint nullable.
- `first_submitted_at` timestamptz nullable.
- `repository_updated_at` timestamptz nullable.
- `venue` text nullable.
- `publication_type` text nullable.
- `is_preprint` boolean nullable.
- `language_code` text nullable.
- `open_access_status` text default `unknown`.
- `landing_page_url` text nullable.
- `oa_pdf_url` text nullable.
- `metadata_confidence` text default `unknown`.
- `created_at`, `updated_at`, `last_verified_at`.

### `paper_source_records`

One row per provider representation:

- `id` UUID primary key.
- `paper_id` UUID foreign key.
- `provider` text (`arxiv`, `semantic_scholar`, `openalex`, `crossref`, `unpaywall`).
- `provider_record_id` text.
- `source_url` text.
- `raw_payload` JSONB.
- `source_first_submitted_at` timestamptz nullable.
- `source_updated_at` timestamptz nullable.
- `source_publication_date` date nullable.
- `retrieved_at` timestamptz.
- Unique (`provider`, `provider_record_id`).

### `paper_authors`

- `paper_id` UUID foreign key.
- `author_order` smallint.
- `author_name` text.
- `author_identifier` text nullable.
- Primary key (`paper_id`, `author_order`).

### `paper_embeddings`

- `paper_id` UUID primary key.
- `embedding` `vector(n)`; choose dimensions to match the configured embedding model.
- `embedding_model` text.
- `content_hash` text.
- `created_at` timestamptz.

Do not hard-code the same vector dimensions if model choice may change. Use a versioned embedding table/model strategy or migrate dimensions deliberately.

### `recommendation_runs`

- `id` UUID primary key.
- `user_id` UUID foreign key.
- `profile_snapshot` JSONB.
- `preferences_snapshot` JSONB.
- `query_plan` JSONB.
- `date_window_start`, `date_window_end` date.
- `sources_used` text array.
- `sources_unavailable` text array.
- `status` text.
- `created_at`, `completed_at`.

### `recommendations`

- `id` UUID primary key.
- `run_id` UUID foreign key.
- `paper_id` UUID foreign key.
- `rank_position` smallint.
- `score_breakdown` JSONB.
- `fit_label` text.
- `difficulty_estimate` text.
- `why_recommended` JSONB.
- `skill_gaps` JSONB.
- `buildability` JSONB.
- `created_at`.

### `paper_analyses`

- `id` UUID primary key.
- `paper_id` UUID foreign key.
- `source_content_hash` text.
- `analysis_schema_version` text.
- `analysis_json` JSONB.
- `evidence_map` JSONB.
- `model_provider` text.
- `model_name` text.
- `created_at`.

### `projects`

- `id` UUID primary key.
- `user_id` UUID foreign key.
- `paper_id` UUID foreign key.
- `paper_analysis_id` UUID nullable foreign key.
- `title` text.
- `project_type` text.
- `status` text default `planning`.
- `blueprint_schema_version` text.
- `blueprint_json` JSONB.
- `created_at`, `updated_at`.

### `project_tasks`

- `id` UUID primary key.
- `project_id` UUID foreign key.
- `title` text.
- `description` text nullable.
- `sequence_order` smallint.
- `status` text default `todo`.
- `estimated_hours` numeric nullable.
- `depends_on` UUID array nullable.
- `created_at`, `updated_at`.

### `saved_papers`

- `user_id` UUID foreign key.
- `paper_id` UUID foreign key.
- `created_at` timestamptz.
- Primary key (`user_id`, `paper_id`).

### `jobs`

- `id` UUID primary key.
- `user_id` UUID foreign key.
- `job_type` text.
- `status` text.
- `payload` JSONB.
- `result_reference` UUID nullable.
- `attempt_count` smallint default 0.
- `last_error_code` text nullable.
- `last_error_summary` text nullable.
- `created_at`, `started_at`, `finished_at`.

## 4. Recommended indexes

- `papers(doi)` unique partial index where DOI is not null.
- `papers(publisher_publication_date DESC)`.
- `papers(publication_year DESC)`.
- `paper_source_records(provider, provider_record_id)` unique.
- `recommendation_runs(user_id, created_at DESC)`.
- `recommendations(run_id, rank_position)` unique.
- `projects(user_id, updated_at DESC)`.
- `project_tasks(project_id, sequence_order)`.
- GIN indexes for selected JSONB/filter columns only when query patterns justify them.
- HNSW or IVFFlat index for pgvector after measuring dataset size and query patterns.

Supabase's pgvector guide documents vector storage and similarity search: https://supabase.com/docs/guides/database/extensions/pgvector. For filtered vector search, test whether approximate indexes return enough matching rows; the docs discuss iterative scans and filtered-search behaviour.

## 5. RLS policy outline

Enable RLS on every user-owned table:

- `student_profiles`: `auth.uid() = user_id`.
- `profile_skills`: `auth.uid() = user_id`.
- `profile_interests`: `auth.uid() = user_id`.
- `student_preferences`: `auth.uid() = user_id`.
- `recommendation_runs`: `auth.uid() = user_id`.
- `projects`: `auth.uid() = user_id`.
- `project_tasks`: only accessible when the parent project belongs to `auth.uid()`.
- `saved_papers`: `auth.uid() = user_id`.

Shared paper metadata is readable to authenticated users. Writes to canonical paper records should be service-only through the backend, not arbitrary browser clients. Never expose the Supabase service-role key to the browser.

## 6. Retention and deletion

- Define a profile deletion workflow that deletes or anonymizes user-owned data.
- Preserve shared scholarly metadata only when the applicable terms permit it.
- Avoid storing full paper text unless access/licence terms and retention policy permit it.
- Provide deletion of saved papers, projects and profile information.
- Keep provider raw payloads only as long as needed for provenance/debugging and allowed by provider terms.

## 7. Migration strategy

Use versioned SQL migrations in source control. Do not make production schema changes manually without a migration. Test migrations on a staging database, and test RLS using two separate test users before release.
