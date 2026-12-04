# Research-to-Project — Product & Engineering Documentation

> Working title. A student-facing platform that discovers research papers suited to a student's background, then turns a selected paper into an evidence-grounded project blueprint.

**Documentation status:** Initial research-backed specification  
**Research checked:** 4 December 2026  
**Product scope:** MVP for computer science / IT students; initial domains are AI/ML, cybersecurity, software engineering and adjacent computing fields.

## The product in one sentence

Help students find research they can realistically build, understand why each paper fits them, and turn a chosen paper into a practical prototype plan.

## Start here

1. [Product requirements](docs/01_PRODUCT_REQUIREMENTS.md)
2. [User journeys and screen map](docs/02_USER_JOURNEYS_AND_SCREENS.md)
3. [Neo-Brutalist design system](docs/03_DESIGN_SYSTEM.md)
4. [System architecture](docs/04_SYSTEM_ARCHITECTURE.md)
5. [Research sources and API integration](docs/05_RESEARCH_SOURCES_AND_APIS.md)
6. [Recommendation engine](docs/06_RECOMMENDATION_ENGINE.md)
7. [Paper analysis and project generation](docs/07_PAPER_ANALYSIS_AND_PROJECT_GENERATION.md)
8. [Data model and database](docs/08_DATA_MODEL_AND_DATABASE.md)
9. [Backend API contract](docs/09_BACKEND_API_CONTRACT.md)
10. [Security, privacy and research integrity](docs/10_SECURITY_PRIVACY_AND_RESEARCH_INTEGRITY.md)
11. [Testing and evaluation](docs/11_TESTING_AND_EVALUATION.md)
12. [MVP roadmap](docs/12_MVP_ROADMAP.md)
13. [AI prompts and output schemas](docs/13_AI_PROMPTS_AND_OUTPUT_SCHEMAS.md)
14. [Product decisions and open questions](docs/14_DECISIONS_AND_OPEN_QUESTIONS.md)
15. [Implementation checklist](docs/15_IMPLEMENTATION_CHECKLIST.md)

## Recommended implementation stack

| Layer | Recommended choice | Reason |
|---|---|---|
| Web app | Next.js App Router + TypeScript | Strong product UI, routing and server/client component model |
| Styling | Tailwind CSS + small component system | Fast iteration while keeping brutalist tokens consistent |
| API | Python + FastAPI | Python ecosystem for paper parsing, ranking and AI workflows |
| Database | Supabase Postgres | Relational data, managed Postgres and authentication integration |
| Vector search | pgvector | Semantic retrieval alongside normal SQL filters |
| Auth | Supabase Auth | JWT-based identity and row-level authorization |
| AI orchestration | Provider-agnostic service interfaces | Keeps model vendor replaceable |
| Jobs | Persistent job table + worker for MVP | Reliable processing for retrieval, PDF parsing and generation |
| Later queue | Redis + Celery/Dramatiq or managed queue | Add when throughput requires it |

## Important product principles

- Retrieve papers from scholarly metadata providers; do not let an LLM invent papers.
- Store source provenance for each bibliographic field.
- Distinguish preprint submission dates from publisher publication dates.
- Rank by fit and buildability, not recency alone.
- Do not force six results when fewer than six satisfy the student's constraints.
- Treat retrieved abstracts and PDFs as untrusted input.
- Ground generated project plans in the source paper and label proposed extensions as platform suggestions.
- Link to the original source; do not re-host papers or imply permission to redistribute them.

## Suggested repository layout

```text
research-to-project/
├── apps/
│   └── web/                 # Next.js application
├── services/
│   └── api/                 # FastAPI service
├── packages/
│   └── shared/              # Shared schemas / generated API types
├── supabase/
│   └── migrations/          # SQL migrations and RLS policies
├── docs/                    # This documentation pack
├── .env.example
└── README.md
```

## Environment variables to plan for

```dotenv
# Web
NEXT_PUBLIC_SITE_URL=http://localhost:3000
NEXT_PUBLIC_SUPABASE_URL=
NEXT_PUBLIC_SUPABASE_ANON_KEY=

# API
API_BASE_URL=http://localhost:8000
SUPABASE_URL=
SUPABASE_SERVICE_ROLE_KEY=
DATABASE_URL=

# Scholarly sources
SEMANTIC_SCHOLAR_API_KEY=
OPENALEX_API_KEY=
CROSSREF_MAILTO=mailto:you@example.com
UNPAYWALL_EMAIL=you@example.com

# AI provider (choose a provider implementation)
LLM_PROVIDER=
LLM_API_KEY=
LLM_MODEL=
EMBEDDING_PROVIDER=
EMBEDDING_API_KEY=
EMBEDDING_MODEL=

# Jobs / observability
JOB_BACKEND=database
REDIS_URL=
SENTRY_DSN=
```

Never expose service-role keys, scholarly API keys or model keys in browser code. See the security document before deployment.

## Research and source references

The detailed API comparison and integration notes are in [05_RESEARCH_SOURCES_AND_APIS.md](docs/05_RESEARCH_SOURCES_AND_APIS.md). Major official references checked on 4 December 2026:

- [arXiv API User's Manual](https://info.arxiv.org/help/api/user-manual.html)
- [arXiv API Terms of Use](https://info.arxiv.org/help/api/tou.html)
- [Semantic Scholar Academic Graph API](https://api.semanticscholar.org/api-docs/)
- [OpenAlex API Reference](https://help.openalex.org/api/)
- [OpenAlex Filtering](https://help.openalex.org/api/filtering/)
- [Crossref REST API](https://www.crossref.org/documentation/retrieve-metadata/rest-api/)
- [Unpaywall REST API](https://unpaywall.org/api)
- [Supabase pgvector documentation](https://supabase.com/docs/guides/database/extensions/pgvector)
- [Supabase Auth documentation](https://supabase.com/docs/guides/auth)
- [Next.js App Router documentation](https://nextjs.org/docs/app)
- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/)
- [OWASP GenAI Security Project](https://genai.owasp.org/)

---

This pack is a starting specification, not a claim that an implementation, API key, evaluation result or legal review already exists. Validate provider access, current terms, pricing and model availability again before production launch.
