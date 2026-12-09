# Research-to-Project

> **Turn academic research into buildable student prototypes — matched to your skills, grounded in paper evidence, and scoped to your semester timeline.**

**Research-to-Project** bridges the gap between dense scholarly literature and hands-on student engineering. Instead of overwhelming an undergraduate with PhD-level theory papers or ungrounded LLM summaries, the platform discovers real peer-reviewed and preprint literature, evaluates **readiness & buildability** against the student's actual skill profile, teaches key domain terminology upfront, and generates an **evidence-mapped prototype blueprint** with trackable milestones.

---

## Core Engineering Guarantees

| Principle | How It Is Enforced |
|---|---|
| **Real Scholarly Metadata Only** | Papers are retrieved exclusively via live **arXiv**, **Semantic Scholar**, and **OpenAlex** adapters and normalized with DOI/arXiv/title deduplication—never fabricated by an LLM. |
| **Strict Date Provenance** | Publisher publication dates (`publisher_publication_date`), initial repository submissions (`first_submitted_at`), and updates (`repository_updated_at`) are stored and surfaced independently. |
| **Skill-Matched Fit Over Hype** | Discovery computes a student **Readiness Tier (1–4)**, applies domain prerequisite gates, attaches a **Vocabulary Primer**, and returns up to **6** diverse candidates rather than padding weak matches. |
| **Evidence-Grounded Blueprints** | Structured paper analyses and project blueprints carry explicit `evidence_refs` tracing claims back to exact excerpts and separating *in-paper facts* from *student adaptations* and *extensions*. |
| **Security & Copyright by Design** | External PDF/landing URLs pass SSRF validation, `%PDF-` magic-byte checks, size/page caps, and prompt-injection sanitization; source-hosted open-access links are used instead of re-hosting PDFs. |

---

## System Architecture

```mermaid
flowchart TB
    subgraph Client["Client Layer (Next.js 15 App Router + TypeScript)"]
        UI["Neo-Brutalist Web UI<br/>(Lenis Smooth Scroll + Shared API Client)"]
        AUTH_UI["Google OAuth & Session<br/>(/auth/sign-in, /auth/callback)"]
    end

    subgraph Supabase["Supabase Platform"]
        SUPA_AUTH["Supabase Auth<br/>(Google OAuth + JWKS / JWT)"]
        PG[("Supabase Postgres<br/>(pgvector + RLS Policies)")]
    end

    subgraph API["FastAPI Modular Monolith (services/api)"]
        GW["JWT Auth + Sliding-Window Rate Limiter"]
        ROUTES["REST API v1 Routers<br/>(/me, /recommendation-runs, /papers,<br/>/saved-papers, /projects, /jobs)"]
        JOBS["Async Background Task Runner"]
        RET["Retrieval & Normalizer Service<br/>(Shared Keep-Alive httpx Pool + TTL Cache)"]
        RANK["Readiness-Aware Ranking Engine<br/>(Tiers 1-4 + Prerequisite Gates + Vocab Primer)"]
        ING["SSRF-Safe Ingestion & Deterministic Analyzer<br/>(Abstract / Permitted PDF Chunking)"]
        BP["Blueprint Generator & Quality Gate<br/>(Gemini Structured Output + Deterministic Fallback)"]
        POOL["Shared AsyncConnectionPool<br/>(psycopg_pool + Batched SQL)"]
    end

    subgraph External["External APIs & Models"]
        ARX["arXiv Atom API"]
        S2["Semantic Scholar Graph API"]
        OA["OpenAlex Works API"]
        GEMINI["Google Gemini API"]
    end

    UI <-->|"OAuth / Session Refresh"| SUPA_AUTH
    UI -->|"Bearer JWT + JSON"| GW
    GW --> ROUTES
    ROUTES <--> POOL
    POOL <--> PG

    ROUTES -->|"202 Accepted + Job/Run ID"| JOBS
    JOBS --> RET
    RET --> ARX
    RET --> S2
    RET --> OA
    RET --> RANK
    RANK --> POOL

    JOBS --> ING
    ING -->|"Evidence Map"| BP
    BP <--> GEMINI
    BP --> POOL
```

---

## End-to-End Pipeline Flow

```mermaid
flowchart LR
    A["1. Student Profile<br/>Year, Knowledge Level,<br/>Skills & Constraints"] --> B["2. Readiness Tier (1-4)<br/>& Search Query Plan"]
    B --> C["3. Multi-Source Retrieval<br/>arXiv + Semantic Scholar<br/>+ OpenAlex (Parallel + TTL Cache)"]
    C --> D["4. Cross-Provider Dedupe<br/>& Genre / Complexity Scoring"]
    D --> E["5. Top-6 Fit Ranking<br/>Why Recommended + Skill Gaps<br/>+ Vocabulary Primer"]
    E --> F["6. Paper Analysis<br/>SSRF-Safe Text Ingestion<br/>+ Audit-Verified Evidence Map"]
    F --> G["7. Project Workspace<br/>Time-Budgeted Blueprint<br/>& Trackable Milestones"]
```

### Request & Background Job Lifecycle

```mermaid
sequenceDiagram
    actor Student
    participant Web as Next.js Web App
    participant Auth as Supabase Auth
    participant API as FastAPI + Rate Limiter
    participant DB as Postgres (Async Pool)
    participant Providers as Scholarly APIs / Gemini

    Student->>Web: Sign in with Google
    Web->>Auth: OAuth PKCE flow
    Auth-->>Web: Access JWT
    Student->>Web: Launch Discovery / Analysis / Blueprint
    Web->>API: POST /v1/recommendation-runs (or /analysis, /projects/from-paper) + Bearer JWT
    API->>API: Verify JWT + Check per-user sliding-window quota
    API->>DB: Insert run/job row (status: queued)
    API-->>Web: 202 Accepted + status_url
    par Background Execution
        API->>Providers: Concurrent HTTP fetch (keep-alive pool + retries)
        API->>API: Normalize, deduplicate, rank, or audit evidence
        API->>DB: Batch persist via executemany + mark succeeded
    and Client Polling
        Web->>API: Poll GET /v1/recommendation-runs/{id} or /v1/jobs/{id}
        API-->>Web: Stage progress -> succeeded
    end
    Web->>API: Fetch ranked papers / analysis / project workspace
    API-->>Web: JSON payload rendered in interactive UI
```

---

## Key Capabilities

1. **Level-Aware Student Matching (`Readiness Tier 1–4`)**
   - Combines academic year, domain knowledge (`beginner` -> `advanced`), and proficiency-weighted skills (`learning` -> `advanced`).
   - Classifies each paper into complexity tiers and genres (`survey_tutorial`, `applied_tool`, `benchmark_dataset`, `theory_proof`) and gates dense frontier theory away from beginners while surfacing accessible entry points.
2. **Research Vocabulary Primer**
   - Automatically extracts technical jargon present in each recommended paper's title/abstract (e.g., RAG, LoRA, quantization, prompt injection, differential privacy, zero-knowledge proofs) and generates plain-English definitions alongside skill-gap insights.
3. **Interactive Student Profile & Discovery Workspace**
   - Guided 4-step onboarding (`/onboarding/profile`, `skills`, `interests`, `preferences`), live readiness tier preview and inline editors in `/settings/profile`, starter discovery presets in `/discover`, filterable ranked results in `/discover/runs/[runId]`, and saved-paper tracking in `/dashboard`.
4. **Evidence-Audited Analysis & Milestone Workspace**
   - `/papers/[paperId]/analysis` inspects paper problem statements, contributions, methodology, datasets/metrics, and clickable evidence references.
   - `/projects/new` scopes an MVP prototype (`core_method_prototype`, `inspired_application`, `extension`, or `faithful_reproduction_attempt`) to weekly hour budgets, creating trackable tasks in `/projects/[projectId]`.

---

## API Surface Summary

| Group | Endpoints | Purpose |
|---|---|---|
| **Health** | `GET /health`, `GET /ready` | Liveness check & pooled database readiness probe |
| **Profile** | `GET /v1/me`, `PUT /v1/me/{profile,skills,interests,preferences}`, `DELETE /v1/me` | Student onboarding, settings updates, and full account data deletion |
| **Discovery** | `POST /v1/recommendation-runs`, `GET /v1/recommendation-runs`, `GET /v1/recommendation-runs/{run_id}`, `GET /v1/recommendation-runs/{run_id}/results` | Queue async scholarly search/ranking runs, poll progress, read ranked top-6 results |
| **Papers & Saved** | `GET /v1/papers/{id}`, `GET /v1/papers/{id}/access`, `POST /v1/papers/{id}/feedback`, `GET/PUT/DELETE /v1/saved-papers/{id}` | Canonical paper metadata, OA link provenance, relevance/difficulty feedback, bookmarking |
| **Analysis & Jobs** | `POST /v1/papers/{id}/analysis`, `GET /v1/papers/{id}/analysis`, `GET /v1/jobs/{job_id}` | Queue evidence-map extraction, poll background job state, retrieve cached analysis |
| **Projects** | `POST /v1/projects/from-paper`, `GET /v1/projects`, `GET/PATCH /v1/projects/{id}`, `PATCH /v1/projects/{id}/tasks/{task_id}` | Generate time-budgeted project blueprints and track task completion |

---

## Performance & Security Engineering

- **Async Postgres Pooling & Batched Writes:** Uses a shared `psycopg_pool.AsyncConnectionPool` (`pool.py`) across all repositories, `executemany` batch upserts for papers/authors/sources/recommendations/skills/tasks, `LEFT JOIN` aggregations for run/task counts, and `asyncio.gather` for concurrent retrieval and independent DB lookups.
- **Keep-Alive External HTTP Client:** Provider adapters share a single configured `httpx.AsyncClient` connection pool (`http.py`) with timeouts, retries, and an in-memory TTL cache for search queries.
- **Defense-in-Depth Security:**
  - Bearer JWT verification against Supabase JWKS/secret with per-user ownership checks on every resource query.
  - Per-user sliding-window rate limits (`429 Retryable`) on recommendation runs, paper analysis, and blueprint generation.
  - SSRF IP/host validation, MIME/`%PDF-` signature verification, byte/page caps, and prompt-injection text sanitization on external papers.

---

## Repository Structure

```text
.
├── apps/
│   └── web/                          # Next.js 15 App Router, TypeScript, Tailwind CSS v4, Lenis
│       └── src/
│           ├── app/                  # Routes: /, /auth/*, /onboarding/*, /discover/*, /dashboard, /papers/*, /projects/*, /settings/profile
│           ├── components/           # AppShell navbar/footer, OnboardingSteps, PaperDateLabels, SmoothScroll
│           └── lib/                  # Typed API client + job polling, shared domain/skill constants, Supabase browser client
├── services/
│   └── api/                          # FastAPI modular monolith (Python 3.12+)
│       ├── app/
│       │   ├── api/                  # /health, /ready, and /v1/* routers
│       │   ├── core/                 # Config, auth (JWT/JWKS), errors, LLM client, logging, rate_limit
│       │   ├── db/                   # Async Postgres pool & repositories (profile, paper, recommendation, analysis, project)
│       │   ├── providers/            # Shared keep-alive HTTP/TTL cache + arXiv, Semantic Scholar, OpenAlex, normalizer
│       │   ├── recommendation/       # Readiness tiers, prerequisite gates, vocabulary primer, top-6 ranking engine
│       │   ├── paper_analysis/       # SSRF-safe ingestion & deterministic evidence-grounded analyzer
│       │   └── projects/             # Gemini/fallback blueprint generator & quality/budget validator
│       └── tests/                    # pytest async unit & integration suite
├── packages/
│   └── shared/                       # Shared @repro/shared TypeScript API error, status, fit & difficulty types
├── supabase/
│   └── migrations/                   # SQL schema + Row-Level Security (RLS) policies
├── research-to-project-docs/         # Full architecture, security, API, and schema specs
├── .github/workflows/ci.yml          # CI: ruff, mypy, pytest + tsc, eslint, next build
├── .env.example                      # Safe environment variable template
└── pnpm-workspace.yaml
```

---

## Tech Stack

| Layer | Technology |
|---|---|
| **Frontend** | Next.js 15 (App Router), React 19, TypeScript 5.7, Tailwind CSS v4, Lenis (`lenis`) |
| **Backend API** | Python 3.12+, FastAPI, Pydantic v2, `uvicorn`, `httpx`, `psycopg[binary,pool]`, `PyJWT`, `pypdf` |
| **AI & Generation** | Google Gemini structured JSON adapter with deterministic fallback |
| **Auth & Storage** | Supabase Auth (Google OAuth + JWT), Supabase Postgres (`pgvector` + RLS) |
| **Scholarly APIs** | arXiv (Atom XML), Semantic Scholar (Graph API), OpenAlex (Works API) |
| **Quality Tooling** | `pnpm` workspaces, `uv`, `ruff`, `mypy --strict`, `pytest`, ESLint |

---

## Local Development

### Prerequisites

- **Node.js** 22+ and **pnpm**
- **Python** 3.12+ and **uv**
- A **Supabase** project for Postgres and Google OAuth authentication

### 1. Configure Environment Variables

Copy [.env.example](.env.example) to create local environment files (git-ignored):

- `services/api/.env` for backend configuration (`DATABASE_URL`, `SUPABASE_URL`, `SUPABASE_JWT_SECRET` or JWKS, optional `LLM_API_KEY`, `SEMANTIC_SCHOLAR_API_KEY`, `OPENALEX_API_KEY`)
- `apps/web/.env.local` for browser-safe variables (`NEXT_PUBLIC_SITE_URL`, `NEXT_PUBLIC_API_BASE_URL`, `NEXT_PUBLIC_SUPABASE_URL`, `NEXT_PUBLIC_SUPABASE_ANON_KEY`)

> [!IMPORTANT]
> Never expose `SUPABASE_SERVICE_ROLE_KEY`, `DATABASE_URL`, or LLM/provider API keys in `NEXT_PUBLIC_*` variables.

### 2. Apply Database Migrations

Apply the SQL migration in [supabase/migrations/20261204000001_initial_schema.sql](supabase/migrations/20261204000001_initial_schema.sql) to your Supabase Postgres database.

### 3. Start Backend & Frontend

```powershell
# Terminal 1: FastAPI backend
cd services/api
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Terminal 2: Next.js web app (from repository root)
pnpm install
pnpm dev:web
```

- Web UI: `http://localhost:3000`
- API Health / Readiness: `http://127.0.0.1:8000/health` and `http://127.0.0.1:8000/ready`

---

## Verification & Checks

Run the same checks enforced by [.github/workflows/ci.yml](.github/workflows/ci.yml):

```powershell
# Backend lint, strict type-checking, and tests
cd services/api
uv run ruff check .
uv run mypy app
uv run pytest

# Frontend typecheck, lint, and production build (from root)
pnpm typecheck:web
pnpm lint:web
pnpm build:web
```

---

## Project Roadmap

- [x] **Phase 0 — Foundation:** Monorepo, `.env.example`, `/health` & `/ready`, Next.js Neo-Brutalist shell, Supabase schema + RLS, CI pipeline.
- [x] **Phase 1 — Auth & Student Profile:** Supabase Google OAuth + JWT verification, `/v1/me/*`, 4-step `/onboarding/*` wizard, interactive `/settings/profile` & deletion.
- [x] **Phase 2 — Scholarly Retrieval:** arXiv, Semantic Scholar, and OpenAlex adapters with keep-alive pooling, retries, TTL caching, normalization, and deduplication.
- [x] **Phase 3 — Readiness & Discovery Engine:** Student Readiness Tiers (`1–4`), domain prerequisite gates, vocabulary primer, top-6 diversity pass, `/discover`, `/dashboard`, and `/papers/[paperId]`.
- [x] **Phase 4 — Paper Analysis & Evidence Map:** SSRF-safe PDF/abstract ingestion, prompt-injection sanitization, evidence audit gate, and `/papers/[paperId]/analysis`.
- [x] **Phase 5 — Project Blueprints & Workspace:** Gemini structured output + deterministic fallback, budget/quality validation, `/projects`, `/projects/new`, and `/projects/[projectId]`.
- [ ] **Phase 6 — Pilot & Evaluation Refinement**

---

## Additional Documentation

Detailed engineering specs (architecture, security invariants, API contracts, and data model) are documented in [research-to-project-docs/README.md](research-to-project-docs/README.md).
