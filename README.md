# Research-to-Project

> **Find research you can actually build.**

A student-facing platform that discovers academic papers suited to an undergraduate CS/IT student's background, explains why each paper fits, and turns a selected paper into an evidence-grounded prototype blueprint.

---

## Core Principles

- **Real scholarly metadata only:** Papers are retrieved from scholarly provider adapters (**arXiv**, **Semantic Scholar**, **OpenAlex**)—never invented by an LLM.
- **Strict date & provenance tracking:** Publisher publication dates (`publisher_publication_date`), repository first-submission dates (`first_submitted_at`), and update dates (`repository_updated_at`) are stored and displayed separately.
- **Fit & buildability over raw recency:** Recommendations return up to **6** ranked papers (never padded with weak matches) with transparent skill-gap and buildability signals.
- **Evidence-grounded blueprints:** Paper facts, platform inferences, student adaptations, and suggested extensions are kept visibly separate.
- **Security & copyright by design:** External papers/PDFs are treated as untrusted input; source-hosted links are used by default without unauthorized PDF re-hosting.

---

## System Architecture

```mermaid
flowchart TD
    U[Student Browser] --> WEB[Next.js App Router]
    WEB --> AUTH[Supabase Auth]
    WEB -->|JWT Bearer| API[FastAPI Modular Monolith]
    API --> DB[(Supabase Postgres + RLS)]
    API --> VEC[(pgvector)]
    API --> JOBS[Job Records / Worker]
    JOBS --> RET[Research Retrieval Service]
    RET --> ARX[arXiv API]
    RET --> S2[Semantic Scholar API]
    RET --> OA[OpenAlex API]
    JOBS --> PAPER[Paper Analysis & Blueprints]
    PAPER --> LLM[LLM / Embedding Adapter]
    LLM --> DB
```

---

## Repository Structure

```text
.
├── apps/
│   └── web/                      # Next.js App Router + TypeScript + Neo-Brutalist UI
├── services/
│   └── api/                      # Python + FastAPI modular monolith + pytest suite
├── packages/
│   └── shared/                   # Shared TypeScript API & domain types
├── supabase/
│   └── migrations/               # Versioned SQL migrations and RLS policies
├── research-to-project-docs/     # Product, architecture, API, and security specs
├── .github/workflows/ci.yml      # CI for API (ruff, mypy, pytest) & Web (tsc, eslint, build)
├── .env.example                  # Environment variable template (no secrets)
└── pnpm-workspace.yaml
```

---

## Tech Stack

| Layer | Choice |
|---|---|
| Frontend | Next.js 15 (App Router), TypeScript, Tailwind CSS v4 (Neo-Brutalist design system) |
| Backend | Python 3.12+, FastAPI, Pydantic v2, `httpx`, `psycopg`, `PyJWT`, `pypdf` |
| AI / LLM | Google Gemini structured output adapter (with deterministic fallback) |
| Database & Auth | Supabase Postgres, `pgvector`, Supabase Auth (Google OAuth + JWT + RLS) |
| Scholarly Sources | arXiv (Atom/XML), Semantic Scholar (Graph API), OpenAlex (Works API) |
| Tooling | `pnpm` workspaces, `uv`, `ruff`, `mypy --strict`, `pytest`, ESLint |

---

## Local Development

### Prerequisites

- **Node.js** 22+ and **pnpm**
- **Python** 3.12+ and **uv**
- A **Supabase** project (or local Supabase CLI) for Postgres + Auth

### 1. Environment Variables

Copy `.env.example` and fill in your credentials:

- `.env` for `services/api/`
- `apps/web/.env.local` for `apps/web/`

Never expose `SUPABASE_SERVICE_ROLE_KEY`, scholarly API keys, or LLM keys in `NEXT_PUBLIC_*` variables.

### 2. Database Migrations

Apply the SQL migrations in `supabase/migrations/` to your Supabase Postgres instance:

- [20261204000001_initial_schema.sql](supabase/migrations/20261204000001_initial_schema.sql)

### 3. Run the Backend API

```powershell
cd services/api
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Health & readiness endpoints:
- `GET http://127.0.0.1:8000/health`
- `GET http://127.0.0.1:8000/ready`

### 4. Run the Frontend Web App

```powershell
pnpm install
pnpm dev:web
```

Open [http://localhost:3000](http://localhost:3000).

---

## Verification & Checks

### Backend (`services/api`)

```powershell
cd services/api
uv run ruff check .
uv run mypy app
uv run pytest
```

### Frontend (`apps/web`)

```powershell
pnpm typecheck:web
pnpm lint:web
pnpm build:web
```

---

## Implementation Status

- [x] **Phase 0 — Foundation:** Monorepo, `.env.example`, FastAPI `/health` & `/ready`, Next.js Neo-Brutalist shell, Supabase schema + RLS, CI workflow.
- [x] **Phase 1 — Student Profile & Auth:** Supabase JWT verification, Google OAuth (`/auth/sign-in` + `/auth/callback`), `/v1/me` endpoints, 4-step `/onboarding/*` flow, and `/settings/profile` (including data deletion).
- [x] **Phase 2 — Research Retrieval:** arXiv, Semantic Scholar, and OpenAlex adapters, rate limiting, retries, TTL caching, DOI/arXiv normalization, cross-provider deduplication, `/v1/papers/{paper_id}`, and fixture-based tests.
- [x] **Phase 3 — Recommendation Engine & Discovery UI:** Level-aware readiness tier (`1`–`4`), deep-domain prerequisite gates (quantum, crypto, formal theory), research vocabulary primer, top-6 diversity pass, `/discover`, `/discover/runs/[runId]`, `/dashboard`, and `/papers/[paperId]`.
- [x] **Phase 4 — Paper Analysis & Evidence Map:** SSRF-safe PDF ingestion, `%PDF-` magic-byte & size/page limits, abstract-only fallback, prompt-injection sanitization, evidence audit gate, `/v1/papers/{id}/analysis`, `/v1/jobs/{id}`, and `/papers/[paperId]/analysis`.
- [x] **Phase 5 — Project Blueprint & Workspace:** Google Gemini structured-output adapter (with deterministic fallback), blueprint quality/time-budget gate, `/v1/projects/*` endpoints, `/projects`, `/projects/new`, and `/projects/[projectId]` task workspace.
- [ ] **Phase 6 — Pilot & Refinement**

---

## Documentation

Full product, architecture, API, and security specifications live in [research-to-project-docs/README.md](research-to-project-docs/README.md).
