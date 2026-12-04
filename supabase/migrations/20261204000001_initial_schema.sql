-- Initial schema and RLS policies for Research-to-Project (Phase 0)
-- Reference: docs/08_DATA_MODEL_AND_DATABASE.md

create extension if not exists pgcrypto;
create extension if not exists vector;

-- ============================================================================
-- User-owned profile & preference tables
-- ============================================================================

create table if not exists public.student_profiles (
    user_id uuid primary key references auth.users (id) on delete cascade,
    display_name text,
    degree_name text,
    branch_name text,
    institution_name text,
    academic_year smallint check (academic_year between 1 and 8),
    domain_knowledge_level text check (
        domain_knowledge_level in ('beginner', 'familiar', 'intermediate', 'advanced')
    ),
    profile_notes text,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create table if not exists public.profile_skills (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    skill_name text not null,
    normalized_skill_name text not null,
    skill_category text not null check (
        skill_category in ('language', 'framework', 'tool', 'concept', 'hardware')
    ),
    proficiency text not null check (
        proficiency in ('learning', 'basic', 'comfortable', 'advanced')
    ),
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    unique (user_id, normalized_skill_name)
);

create table if not exists public.profile_interests (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    domain_key text not null,
    topic_text text not null,
    priority smallint not null default 3 check (priority between 1 and 5),
    created_at timestamptz not null default now()
);

create table if not exists public.student_preferences (
    user_id uuid primary key references auth.users (id) on delete cascade,
    publication_window_years smallint not null default 2 check (publication_window_years > 0),
    publication_from_date date,
    publication_to_date date,
    project_types text[] not null default '{}',
    hours_per_week numeric(4, 1) check (hours_per_week is null or hours_per_week > 0),
    duration_weeks smallint check (duration_weeks is null or duration_weeks > 0),
    team_preference text not null default 'either' check (
        team_preference in ('solo', 'team', 'either')
    ),
    budget_preference text not null default 'free_only',
    hardware_constraints jsonb not null default '{}'::jsonb,
    include_preprints boolean not null default true,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

-- ============================================================================
-- Shared scholarly paper tables (service-role write, authenticated read)
-- ============================================================================

create table if not exists public.papers (
    id uuid primary key default gen_random_uuid(),
    normalized_title text not null,
    title text not null,
    abstract text,
    doi text,
    publisher_publication_date date,
    publication_year smallint,
    first_submitted_at timestamptz,
    repository_updated_at timestamptz,
    venue text,
    publication_type text,
    is_preprint boolean,
    language_code text,
    open_access_status text not null default 'unknown',
    landing_page_url text,
    oa_pdf_url text,
    metadata_confidence text not null default 'unknown',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now(),
    last_verified_at timestamptz
);

create unique index if not exists idx_papers_doi_unique
    on public.papers (lower(doi))
    where doi is not null;

create index if not exists idx_papers_publisher_pub_date
    on public.papers (publisher_publication_date desc);

create index if not exists idx_papers_publication_year
    on public.papers (publication_year desc);

create table if not exists public.paper_source_records (
    id uuid primary key default gen_random_uuid(),
    paper_id uuid not null references public.papers (id) on delete cascade,
    provider text not null check (
        provider in ('arxiv', 'semantic_scholar', 'openalex', 'crossref', 'unpaywall')
    ),
    provider_record_id text not null,
    source_url text,
    raw_payload jsonb not null default '{}'::jsonb,
    source_first_submitted_at timestamptz,
    source_updated_at timestamptz,
    source_publication_date date,
    retrieved_at timestamptz not null default now(),
    unique (provider, provider_record_id)
);

create table if not exists public.paper_authors (
    paper_id uuid not null references public.papers (id) on delete cascade,
    author_order smallint not null,
    author_name text not null,
    author_identifier text,
    primary key (paper_id, author_order)
);

-- Note: vector dimension 1536 is an initial default; migrate deliberately if embedding model changes.
create table if not exists public.paper_embeddings (
    paper_id uuid primary key references public.papers (id) on delete cascade,
    embedding vector(1536) not null,
    embedding_model text not null,
    content_hash text not null,
    created_at timestamptz not null default now()
);

create table if not exists public.paper_analyses (
    id uuid primary key default gen_random_uuid(),
    paper_id uuid not null references public.papers (id) on delete cascade,
    source_content_hash text not null,
    analysis_schema_version text not null,
    analysis_json jsonb not null,
    evidence_map jsonb not null default '[]'::jsonb,
    model_provider text not null,
    model_name text not null,
    created_at timestamptz not null default now()
);

-- ============================================================================
-- User-owned runs, recommendations, projects, tasks, saved papers, jobs
-- ============================================================================

create table if not exists public.recommendation_runs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    profile_snapshot jsonb not null default '{}'::jsonb,
    preferences_snapshot jsonb not null default '{}'::jsonb,
    query_plan jsonb not null default '{}'::jsonb,
    date_window_start date,
    date_window_end date,
    sources_used text[] not null default '{}',
    sources_unavailable text[] not null default '{}',
    status text not null default 'queued' check (
        status in ('queued', 'running', 'retrying', 'succeeded', 'failed', 'cancelled')
    ),
    created_at timestamptz not null default now(),
    completed_at timestamptz
);

create index if not exists idx_recommendation_runs_user_created
    on public.recommendation_runs (user_id, created_at desc);

create table if not exists public.recommendations (
    id uuid primary key default gen_random_uuid(),
    run_id uuid not null references public.recommendation_runs (id) on delete cascade,
    paper_id uuid not null references public.papers (id) on delete cascade,
    rank_position smallint not null check (rank_position between 1 and 6),
    score_breakdown jsonb not null default '{}'::jsonb,
    fit_label text not null check (fit_label in ('strong_fit', 'good_fit', 'stretch')),
    difficulty_estimate text not null check (
        difficulty_estimate in ('accessible', 'intermediate', 'advanced', 'stretch')
    ),
    why_recommended jsonb not null default '[]'::jsonb,
    skill_gaps jsonb not null default '[]'::jsonb,
    buildability jsonb not null default '{}'::jsonb,
    created_at timestamptz not null default now(),
    unique (run_id, rank_position)
);

create table if not exists public.projects (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    paper_id uuid not null references public.papers (id) on delete restrict,
    paper_analysis_id uuid references public.paper_analyses (id) on delete set null,
    title text not null,
    project_type text not null,
    status text not null default 'planning',
    blueprint_schema_version text not null,
    blueprint_json jsonb not null,
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists idx_projects_user_updated
    on public.projects (user_id, updated_at desc);

create table if not exists public.project_tasks (
    id uuid primary key default gen_random_uuid(),
    project_id uuid not null references public.projects (id) on delete cascade,
    title text not null,
    description text,
    sequence_order smallint not null,
    status text not null default 'todo' check (
        status in ('todo', 'in_progress', 'done', 'skipped')
    ),
    estimated_hours numeric(5, 1),
    depends_on uuid[] not null default '{}',
    created_at timestamptz not null default now(),
    updated_at timestamptz not null default now()
);

create index if not exists idx_project_tasks_project_order
    on public.project_tasks (project_id, sequence_order);

create table if not exists public.saved_papers (
    user_id uuid not null references auth.users (id) on delete cascade,
    paper_id uuid not null references public.papers (id) on delete cascade,
    created_at timestamptz not null default now(),
    primary key (user_id, paper_id)
);

create table if not exists public.jobs (
    id uuid primary key default gen_random_uuid(),
    user_id uuid not null references auth.users (id) on delete cascade,
    job_type text not null,
    status text not null default 'queued' check (
        status in ('queued', 'running', 'retrying', 'succeeded', 'failed', 'cancelled')
    ),
    payload jsonb not null default '{}'::jsonb,
    result_reference uuid,
    attempt_count smallint not null default 0,
    last_error_code text,
    last_error_summary text,
    created_at timestamptz not null default now(),
    started_at timestamptz,
    finished_at timestamptz
);

-- ============================================================================
-- Row Level Security (RLS)
-- ============================================================================

alter table public.student_profiles enable row level security;
alter table public.profile_skills enable row level security;
alter table public.profile_interests enable row level security;
alter table public.student_preferences enable row level security;
alter table public.recommendation_runs enable row level security;
alter table public.recommendations enable row level security;
alter table public.projects enable row level security;
alter table public.project_tasks enable row level security;
alter table public.saved_papers enable row level security;
alter table public.jobs enable row level security;

alter table public.papers enable row level security;
alter table public.paper_source_records enable row level security;
alter table public.paper_authors enable row level security;
alter table public.paper_embeddings enable row level security;
alter table public.paper_analyses enable row level security;

-- User-owned policies
create policy "student_profiles_owner_all"
    on public.student_profiles for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "profile_skills_owner_all"
    on public.profile_skills for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "profile_interests_owner_all"
    on public.profile_interests for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "student_preferences_owner_all"
    on public.student_preferences for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "recommendation_runs_owner_all"
    on public.recommendation_runs for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "recommendations_owner_select"
    on public.recommendations for select
    using (
        exists (
            select 1 from public.recommendation_runs r
            where r.id = recommendations.run_id and r.user_id = auth.uid()
        )
    );

create policy "projects_owner_all"
    on public.projects for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "project_tasks_owner_all"
    on public.project_tasks for all
    using (
        exists (
            select 1 from public.projects p
            where p.id = project_tasks.project_id and p.user_id = auth.uid()
        )
    )
    with check (
        exists (
            select 1 from public.projects p
            where p.id = project_tasks.project_id and p.user_id = auth.uid()
        )
    );

create policy "saved_papers_owner_all"
    on public.saved_papers for all
    using (auth.uid() = user_id)
    with check (auth.uid() = user_id);

create policy "jobs_owner_select"
    on public.jobs for select
    using (auth.uid() = user_id);

-- Shared scholarly metadata: authenticated read-only (writes via service_role)
create policy "papers_authenticated_read"
    on public.papers for select
    to authenticated
    using (true);

create policy "paper_source_records_authenticated_read"
    on public.paper_source_records for select
    to authenticated
    using (true);

create policy "paper_authors_authenticated_read"
    on public.paper_authors for select
    to authenticated
    using (true);

create policy "paper_analyses_authenticated_read"
    on public.paper_analyses for select
    to authenticated
    using (true);
