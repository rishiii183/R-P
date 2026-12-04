# 04 — System Architecture

## 1. Architecture goals

- Separate the web experience from scholarly-source integration and AI processing.
- Keep scholarly provider APIs behind backend adapters.
- Store normalized paper records with field-level provenance.
- Make long-running retrieval and document-analysis jobs resumable.
- Keep model providers replaceable.
- Ensure untrusted papers cannot invoke privileged tools or actions.

## 2. High-level architecture

```mermaid
flowchart TD
    U[Student browser] --> WEB[Next.js App Router]
    WEB --> AUTH[Supabase Auth]
    WEB --> API[FastAPI service]
    API --> DB[(Supabase Postgres)]
    API --> VEC[(pgvector)]
    API --> JOBS[Job records / worker]
    JOBS --> RET[Research retrieval service]
    RET --> ARX[arXiv API]
    RET --> S2[Semantic Scholar API]
    RET --> OA[OpenAlex API]
    RET --> CR[Crossref API]
    RET --> UW[Unpaywall DOI lookup]
    JOBS --> PAPER[Paper text extraction]
    PAPER --> LLM[LLM / embedding adapter]
    LLM --> DB
    API --> OBS[Logs / metrics / tracing]
```

## 3. Recommended technology choices

| Layer | MVP choice | Notes |
|---|---|---|
| Web | Next.js App Router + TypeScript | Server Components for data-first pages; Client Components for interactive forms and controls |
| UI | Tailwind CSS + project components | Use tokens from the design-system document |
| Backend | FastAPI | Owns provider requests, ranking, extraction and generation |
| Database | Supabase Postgres | Relational storage and managed Postgres |
| Auth | Supabase Auth | Validate JWTs in API; use RLS for user-owned records |
| Semantic search | pgvector | Store profile/paper embeddings where useful; use SQL filters alongside vector search |
| PDF extraction | PyMuPDF or equivalent parser | Extract text and page numbers; parsing must be isolated and size-limited |
| Job execution | `jobs` table + worker process | API returns `202 Accepted`; worker updates status |
| Queue upgrade | Redis with Celery/Dramatiq or a managed queue | Only add when volume or retry requirements need it |
| Hosting | Next.js host + Python API host + Supabase | Select regions and limits based on privacy, cost and availability |

Next.js App Router documentation describes its file-system router and use of Server Components, Suspense and Server Functions: https://nextjs.org/docs/app. Supabase provides JWT-based authentication and RLS integration: https://supabase.com/docs/guides/auth. Supabase pgvector documentation: https://supabase.com/docs/guides/database/extensions/pgvector.

## 4. Service boundaries

### Web application

Responsibilities:

- Authentication UI and session-aware navigation.
- Student onboarding and profile editing.
- Discover form and filters.
- Recommendation results and paper details.
- Paper-analysis and project-workspace presentation.
- Client-side progress polling or server-sent updates.

The browser must never call scholarly APIs or LLM APIs using secret credentials.

### API service

Responsibilities:

- Validate authenticated user and request shape.
- Read and update profile/preferences.
- Create discovery and analysis jobs.
- Orchestrate source adapters.
- Normalize and de-duplicate paper records.
- Run ranking and save recommendation snapshots.
- Build evidence-grounded paper analysis and project blueprints.
- Enforce per-user quotas and provider rate limits.

### Research-provider adapters

Each provider adapter must implement a common contract:

```python
class ResearchProvider(Protocol):
    async def search(self, query: SearchQuery) -> list[RawPaperRecord]: ...
    async def get_by_identifier(self, identifier: str) -> RawPaperRecord | None: ...
```

Each adapter handles its own query syntax, authentication, retries, pagination, rate limits and response parsing.

### AI service

Provide provider-independent interfaces:

```python
class LLMClient(Protocol):
    async def generate_structured(self, *, system: str, user: str, schema: type) -> object: ...

class EmbeddingClient(Protocol):
    async def embed(self, texts: list[str]) -> list[list[float]]: ...
```

Validate all AI output with Pydantic or equivalent before persistence.

## 5. Job lifecycle

Long operations should not run inside a single browser request.

```mermaid
stateDiagram-v2
    [*] --> queued
    queued --> running
    running --> succeeded
    running --> retrying
    retrying --> running
    running --> failed
    queued --> cancelled
    succeeded --> [*]
    failed --> [*]
    cancelled --> [*]
```

Every job stores:

- `id`, `user_id`, `job_type`, `status`.
- `input_snapshot` (validated, non-secret request fields).
- `progress_stage` (not a fake percentage).
- `attempt_count`, `last_error_code`, `last_error_summary`.
- `created_at`, `started_at`, `finished_at`.
- `result_reference` and `correlation_id`.

Use bounded retries with exponential backoff and jitter for retryable provider errors. Do not retry invalid requests or permanent authorization errors.

## 6. Data flow: discovery

1. Web submits profile and optional query overrides.
2. API validates the user and snapshots the profile/preferences used for this run.
3. Query generator expands interests into several search queries.
4. Provider adapters search in parallel within each provider's rate limit.
5. Raw records are persisted or logged for provenance.
6. Normalizer maps metadata to the canonical paper model.
7. Deduplication groups records representing the same work or related preprint/published versions.
8. Date, domain and preference filters run.
9. Recommendation engine scores candidates.
10. Diversity pass selects up to six non-redundant papers.
11. Persist recommendation-run snapshot and return results.

## 7. Data flow: project generation

1. Student selects a paper and project style.
2. API resolves paper source and permitted full-text availability.
3. Text extraction produces sectioned, page-indexed chunks.
4. AI analysis extracts structured paper facts with evidence references.
5. Deterministic feasibility rules combine paper evidence and student skill profile.
6. Blueprint generator creates an implementation-specific plan.
7. Schema validation and evidence audit run.
8. Persist the blueprint and source/evidence map.
9. Student edits or accepts the plan.

## 8. Caching strategy

- Cache provider searches by normalized query, date window, source and field set.
- Cache paper-by-ID lookups.
- Use a modest TTL for fresh discovery results; refresh metadata on a schedule or when a detail page is opened after expiry.
- Keep user-specific ranking separate from shared raw paper metadata.
- Cache embeddings by normalized text hash and embedding model version.
- Cache AI paper analyses by paper version, accessible text hash and analysis schema version.
- Invalidate analyses when source version or parser output changes.

## 9. Failure handling

- One provider failing should not necessarily fail the entire search.
- Record partial source coverage and show it in results.
- Never silently replace unavailable metadata with model-generated values.
- If no provider returns usable results, show a retryable error.
- If full-text parsing fails, fall back to abstract-only analysis and label the limitations.
- If AI generation fails schema validation, retry once with a repair strategy; otherwise surface a clear failure.

## 10. Deployment topology

For a first pilot:

- Deploy Next.js separately from FastAPI.
- Use Supabase for Postgres/Auth/pgvector.
- Run one worker process for jobs.
- Keep a development/staging environment separate from production.
- Store secrets in the deployment platform's secret manager.
- Add health checks for API, database and worker.

Do not introduce microservices for every internal module. Start as a modular monolith: one FastAPI codebase with clearly separated packages.
