# 12 — MVP Roadmap

## Guiding principle

Build one complete vertical slice first: profile → paper retrieval → ranking → paper detail → blueprint. Do not build every future feature before proving that students value the core workflow.

## Phase 0 — Project foundation

**Deliverables**

- Repository and package structure.
- Local development setup.
- Supabase project and initial migrations.
- Next.js app with brutalist tokens and navigation shell.
- FastAPI app with health endpoint and settings.
- Typed API/client contract.
- CI for lint, type checks and tests.

**Exit criteria**

- Web, API and database work locally.
- Secrets are loaded from environment and not committed.
- A staging deployment path exists.

## Phase 1 — Student profile

**Deliverables**

- Authentication.
- Onboarding flow.
- Skills and interests editor.
- Student preferences including year window and project constraints.
- RLS policies and privacy controls.

**Exit criteria**

- User can save, resume and edit their profile.
- Cross-user access tests pass.

## Phase 2 — Research retrieval

**Deliverables**

- arXiv adapter.
- Semantic Scholar adapter.
- OpenAlex adapter.
- Canonical paper schema.
- Provider rate limiter, cache and retry logic.
- DOI/arXiv/provider-ID deduplication.
- Source provenance and date semantics.

**Exit criteria**

- A query can retrieve, normalize and merge records from at least two sources.
- Date fields are correctly labelled.
- Partial source failure is handled.

## Phase 3 — Recommendation engine

**Deliverables**

- Query expansion from student profile.
- Hard filters and soft ranking.
- Skill-gap estimate.
- Buildability evidence extraction.
- Top-six diversity pass.
- Explanation schema and results screen.

**Exit criteria**

- Recommendations include source links and why-fit explanations.
- Fewer-than-six behaviour works.
- Initial manually labelled quality test completed.

## Phase 4 — Paper analysis

**Deliverables**

- Full-text access resolver.
- Abstract-only fallback.
- Safe text extraction worker.
- Section/page-aware chunks.
- Structured paper analysis.
- Evidence map.

**Exit criteria**

- Analysis accurately separates known facts from unknowns.
- PDF parser limits and source-access policy are enforced.

## Phase 5 — Project blueprint

**Deliverables**

- Project style and constraints form.
- Research-to-build mapping.
- Architecture and module breakdown.
- Milestones, evaluation plan and skill-gap roadmap.
- Save blueprint and project workspace.

**Exit criteria**

- A reviewer can trace paper facts to the source.
- Platform additions are labelled as adaptations/extensions.
- Project tasks are editable and trackable.

## Phase 6 — Pilot and refinement

**Deliverables**

- Pilot with a small cohort of CS students.
- Recommendation feedback collection.
- Blueprint reviewer rubric.
- Operational metrics and cost tracking.
- Bug fixes and quality improvements.

**Exit criteria**

- Evidence of repeated student value.
- Known limits and quality gaps are documented.
- A clear decision exists on whether to expand domains or add features.

## Later features (not MVP blockers)

- Research chat across multiple papers.
- Paper comparison and literature maps.
- Generate a starter repository after user approval.
- GitHub repository creation and issue generation.
- Mentor/reviewer collaboration.
- Team matching.
- Saved searches and research alerts.
- Domain expansion beyond computing.
- Export blueprint to Markdown/PDF.

## Build order recommendation

Prioritise correctness before model sophistication. A simple, traceable ranker using good metadata is more useful than a complicated agent that hallucinates papers or mislabels dates.
