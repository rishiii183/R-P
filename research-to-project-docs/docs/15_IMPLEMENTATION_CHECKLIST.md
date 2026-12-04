# 15 — Implementation Checklist

Use this as the issue/PR checklist. Do not mark an item complete until code and tests exist.

## Foundation

- [ ] Create monorepo or clearly separated web/API repositories.
- [ ] Add `.env.example` with placeholders only.
- [ ] Set up linting, formatting, type checking and CI.
- [ ] Create local, staging and production configuration.
- [ ] Add API health and readiness endpoints.
- [ ] Set up structured logs and request IDs.

## Database and auth

- [ ] Create Supabase project.
- [ ] Add versioned SQL migrations.
- [ ] Create profile, skill, interest and preference tables.
- [ ] Create papers and source-record tables.
- [ ] Create recommendation/job/project tables.
- [ ] Enable RLS on user-owned tables.
- [ ] Test isolation with two users.
- [ ] Implement profile deletion and data-retention rules.

## Frontend

- [ ] Build Neo-Brutalist token system.
- [ ] Build responsive app shell and navigation.
- [ ] Build authentication screens.
- [ ] Build onboarding profile flow.
- [ ] Build skill and interest editor.
- [ ] Build preferences form.
- [ ] Build discovery form and filters.
- [ ] Build recommendation cards and states.
- [ ] Build paper detail page.
- [ ] Build analysis page.
- [ ] Build project blueprint and task workspace.
- [ ] Check keyboard navigation and contrast.

## Scholarly sources

- [ ] Implement arXiv adapter.
- [ ] Add a strict sequential request throttle for arXiv.
- [ ] Implement Semantic Scholar adapter.
- [ ] Apply provider-specific API key and quota handling.
- [ ] Implement OpenAlex adapter.
- [ ] Add Crossref DOI enrichment.
- [ ] Add Unpaywall DOI lookup only (do not use retired search endpoint).
- [ ] Save provider fixtures for tests.
- [ ] Normalize metadata and dates.
- [ ] Implement DOI and provider-ID deduplication.
- [ ] Group related preprint/published versions cautiously.
- [ ] Preserve source provenance.
- [ ] Implement cache and retry behaviour.

## Recommendation engine

- [ ] Generate bounded topic queries from student profile.
- [ ] Implement hard filters.
- [ ] Implement semantic relevance scoring.
- [ ] Implement skill fit scoring.
- [ ] Implement buildability feature extraction.
- [ ] Implement preference and recency scoring.
- [ ] Implement diversity selection.
- [ ] Return up to six candidates.
- [ ] Add transparent recommendation explanations.
- [ ] Add feedback capture.
- [ ] Build a labelled offline evaluation set.

## Paper analysis

- [ ] Resolve source URLs and access metadata.
- [ ] Implement abstract-only fallback.
- [ ] Implement safe PDF/text ingestion where permitted.
- [ ] Isolate parsers and enforce resource limits.
- [ ] Extract page/section references.
- [ ] Implement structured extraction prompts/schemas.
- [ ] Build evidence map.
- [ ] Add unsupported-claim audit.
- [ ] Version analysis by source hash and prompt/schema version.

## Project generation

- [ ] Generate paper-fact summary.
- [ ] Generate student-specific feasibility analysis.
- [ ] Generate architecture and modules.
- [ ] Generate milestones and evaluation plan.
- [ ] Label reproduction/prototype/inspired application/extension.
- [ ] Validate blueprint against evidence.
- [ ] Persist and display blueprint.
- [ ] Add project task tracking.

## Security and production readiness

- [ ] Keep all keys server-side.
- [ ] Enforce JWT authorization and RLS.
- [ ] Add per-user request and cost limits.
- [ ] Add SSRF protections for remote fetches.
- [ ] Add prompt-injection resistance and least privilege.
- [ ] Sanitize and safely render AI outputs.
- [ ] Ensure generated code is never auto-executed.
- [ ] Add provider outage/429 tests.
- [ ] Add worker retry/idempotency tests.
- [ ] Review provider terms and copyright handling.
- [ ] Review privacy policy and retention rules.
- [ ] Add alerting for failures and abnormal cost.

## Pilot

- [ ] Recruit a small group of CS students.
- [ ] Test onboarding clarity.
- [ ] Review top-six recommendation relevance.
- [ ] Review difficulty and feasibility estimates.
- [ ] Review project blueprints with a technical mentor.
- [ ] Fix high-severity evidence and metadata errors.
- [ ] Decide whether to expand domains or add starter-code generation.
