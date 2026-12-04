# 16 — Local Development and Deployment Guide

This guide describes the intended setup. Exact package versions and provider configuration should be pinned when the repositories are created.

## 1. Prerequisites

- Node.js LTS compatible with the selected Next.js release.
- pnpm or npm (choose one package manager for the repository and commit its lockfile).
- Python 3.12+ or the Python version selected for the deployment platform.
- `uv` or another locked Python dependency manager.
- Supabase project for hosted Postgres/Auth, or Supabase CLI for local development.
- Git.

Check the current Next.js installation guide before creating the app: https://nextjs.org/docs/app/getting-started/installation.

## 2. Suggested repository structure

```text
research-to-project/
├── apps/
│   └── web/
│       ├── app/
│       ├── components/
│       ├── lib/
│       └── package.json
├── services/
│   └── api/
│       ├── app/
│       │   ├── api/
│       │   ├── core/
│       │   ├── db/
│       │   ├── providers/
│       │   ├── recommendation/
│       │   ├── paper_analysis/
│       │   ├── projects/
│       │   └── workers/
│       ├── tests/
│       └── pyproject.toml
├── packages/
│   └── shared/
├── supabase/
│   └── migrations/
├── docs/
├── AGENTS.md
├── README.md
└── .env.example
```

## 3. Environment setup

Create `.env.local` for the web app and `.env` for the API/worker. Keep both out of version control. Copy the variable names from the root README and add secrets only to local environment files or secret management.

Do not put any secret in a variable prefixed with `NEXT_PUBLIC_`. Only values intended to be visible to every browser user may use that prefix.

## 4. Local startup sequence

The exact commands depend on the selected package manager and Python tool. The intended sequence is:

1. Start or connect to Supabase/Postgres.
2. Apply database migrations.
3. Start the FastAPI service.
4. Start the background worker.
5. Start the Next.js web app.

Example commands once the services are scaffolded:

```bash
# API (from services/api)
uv sync
uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

# Web (from apps/web)
pnpm install
pnpm dev
```

These commands assume the proposed folder/module names; adjust them to the actual scaffold.

## 5. Database workflow

- Store schema changes in `supabase/migrations/`.
- Apply migrations to local/staging before production.
- Seed only synthetic or licensed test data.
- Add RLS policies alongside table creation, not as a later cleanup task.
- Test data access as two separate authenticated users.
- Keep shared paper metadata separate from user-owned tables.

Supabase local development guide: https://supabase.com/docs/guides/local-development.

## 6. API and worker workflow

- FastAPI should expose `/health` and `/ready`.
- Worker should expose or emit a heartbeat so deployment can detect a stalled process.
- Jobs should be idempotent or protected against duplicate submission.
- Persist job state before acknowledging the request.
- Do not rely on FastAPI `BackgroundTasks` for heavy, multi-minute or restart-sensitive work. FastAPI's documentation recommends larger tools such as Celery for heavy work that may run in separate processes/servers: https://fastapi.tiangolo.com/tutorial/background-tasks/.

## 7. Deployment environments

Maintain separate environments:

- **Development:** local services and test keys.
- **Staging:** production-like settings, test users and provider quotas.
- **Production:** strict secrets, quotas, monitoring and backups.

Never copy production user data into local development without an approved, privacy-safe process.

## 8. Deployment checks

Before release:

- [ ] Web build succeeds.
- [ ] API tests pass.
- [ ] Worker tests pass.
- [ ] Database migrations apply cleanly.
- [ ] RLS policies are tested.
- [ ] Health and readiness checks pass.
- [ ] Environment variables are configured server-side.
- [ ] Provider keys and model credentials are valid.
- [ ] Provider rate limiting and cost limits are enabled.
- [ ] Logs redact secrets and sensitive user content.
- [ ] Error tracking and alerting are enabled.
- [ ] Backups and restore procedure are documented.
- [ ] Privacy, copyright and provider terms are reviewed.

## 9. Observability minimum

Track:

- API request latency and error rate.
- Worker job duration, retry count and failed jobs.
- Provider latency, 429 and 5xx rate.
- Results per provider and partial-source failures.
- Recommendation generation duration.
- Paper analysis and blueprint generation token usage/cost.
- PDF extraction failures and size-limit rejections.
- Database query latency and connection errors.

Avoid logging full prompts, profile contents, paper full text or API keys by default.
