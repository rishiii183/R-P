# 09 — Backend API Contract

**Base path:** `/v1`  
**Auth:** Supabase JWT bearer token for all user-owned endpoints  
**Content type:** `application/json`

The examples below are a proposed contract. Final OpenAPI/Pydantic models should be generated from the FastAPI implementation.

## 1. Conventions

- Use UUIDs for application IDs.
- Return `202 Accepted` for work that continues asynchronously.
- Every job has a status endpoint or status field.
- Validate all request bodies with Pydantic.
- Use stable error codes; never leak stack traces or provider secrets.
- Include request/correlation IDs in responses and logs.
- Use cursor pagination for long lists.

## 2. Profile endpoints

### `GET /v1/me`

Returns the authenticated student's profile and preferences.

### `PUT /v1/me/profile`

Example request:

```json
{
  "display_name": "Student",
  "degree_name": "B.Tech",
  "branch_name": "Computer Science",
  "academic_year": 2,
  "domain_knowledge_level": "beginner"
}
```

### `PUT /v1/me/skills`

```json
{
  "skills": [
    { "name": "Python", "category": "language", "proficiency": "comfortable" },
    { "name": "PyTorch", "category": "framework", "proficiency": "learning" }
  ]
}
```

### `PUT /v1/me/interests`

```json
{
  "interests": [
    { "domain": "cybersecurity", "topic": "LLM application security", "priority": 1 },
    { "domain": "artificial_intelligence", "topic": "RAG systems", "priority": 2 }
  ]
}
```

### `PUT /v1/me/preferences`

```json
{
  "publication_window_years": 2,
  "project_types": ["prototype", "research_reproduction"],
  "hours_per_week": 8,
  "duration_weeks": 6,
  "team_preference": "solo",
  "budget_preference": "free_only",
  "include_preprints": true
}
```

## 3. Recommendation endpoints

### `POST /v1/recommendation-runs`

Starts a recommendation job.

```json
{
  "topic_override": "prompt injection detection in LLMs",
  "domains": ["cybersecurity", "artificial_intelligence"],
  "publication_window_years": 2,
  "must_have_open_access_full_text": false,
  "max_results": 6
}
```

Response `202`:

```json
{
  "run_id": "uuid",
  "status": "queued",
  "status_url": "/v1/recommendation-runs/uuid"
}
```

### `GET /v1/recommendation-runs/{run_id}`

Returns status and result summary:

```json
{
  "run_id": "uuid",
  "status": "succeeded",
  "progress_stage": "complete",
  "sources_used": ["arxiv", "semantic_scholar", "openalex"],
  "sources_unavailable": [],
  "date_window": {
    "from": "2024-12-04",
    "to": "2026-12-04"
  },
  "recommendation_count": 6,
  "completed_at": "2026-12-04T00:00:00Z"
}
```

### `GET /v1/recommendation-runs/{run_id}/results`

Returns a list of ranked recommendation objects with canonical paper ID, source identifiers, metadata, rank, fit explanation, skill gaps and buildability evidence.

## 4. Paper endpoints

### `GET /v1/papers/{paper_id}`

Returns canonical metadata, source records and date semantics.

### `GET /v1/papers/{paper_id}/access`

Returns available source URLs and access status. Do not return a URL that the provider did not supply or that policy forbids.

### `POST /v1/papers/{paper_id}/analysis`

```json
{
  "analysis_depth": "full_if_available",
  "preferred_language": "en"
}
```

Response `202`:

```json
{
  "job_id": "uuid",
  "status": "queued",
  "status_url": "/v1/jobs/uuid"
}
```

### `GET /v1/papers/{paper_id}/analysis`

Returns structured research analysis, evidence references and limitations of the inspected material.

### `POST /v1/papers/{paper_id}/feedback`

```json
{
  "relevance": "relevant",
  "difficulty_feedback": "too_difficult",
  "would_build": false,
  "reason": "requires more GPU resources than available"
}
```

## 5. Project endpoints

### `POST /v1/projects/from-paper`

```json
{
  "paper_id": "uuid",
  "project_type": "core_method_prototype",
  "constraints": {
    "duration_weeks": 6,
    "hours_per_week": 8,
    "solo": true,
    "budget": "free_only"
  }
}
```

Response `202` with project generation job ID.

### `GET /v1/projects/{project_id}`

Returns blueprint, status, original paper references and milestones.

### `PATCH /v1/projects/{project_id}`

Updates title, scope notes or status. Do not accept arbitrary client-provided model output as trusted source evidence.

### `PATCH /v1/projects/{project_id}/tasks/{task_id}`

Updates task status and optional notes.

## 6. Saved papers

- `GET /v1/saved-papers`
- `PUT /v1/saved-papers/{paper_id}` — save.
- `DELETE /v1/saved-papers/{paper_id}` — unsave.

## 7. Job endpoint

### `GET /v1/jobs/{job_id}`

Returns:

```json
{
  "job_id": "uuid",
  "status": "running",
  "progress_stage": "ranking_candidates",
  "attempt": 1,
  "created_at": "2026-12-04T00:00:00Z",
  "updated_at": "2026-12-04T00:00:08Z"
}
```

Use stage labels instead of arbitrary progress percentages unless the worker can calculate real progress.

## 8. Error format

```json
{
  "error": {
    "code": "PROVIDER_RATE_LIMITED",
    "message": "One research source is temporarily unavailable. Other sources may still return results.",
    "retryable": true,
    "request_id": "uuid"
  }
}
```

Suggested codes:

- `VALIDATION_ERROR`
- `PROFILE_INCOMPLETE`
- `PROVIDER_RATE_LIMITED`
- `PROVIDER_UNAVAILABLE`
- `NO_QUALIFYING_PAPERS`
- `PAPER_FULL_TEXT_UNAVAILABLE`
- `PAPER_TEXT_EXTRACTION_FAILED`
- `AI_OUTPUT_INVALID`
- `RESOURCE_LIMIT_REACHED`
- `NOT_FOUND`
- `FORBIDDEN`

## 9. Rate limits and quotas

Add application-level limits for:

- Recommendation runs per user per hour/day.
- Paper analyses per user per day.
- Project blueprint generations per user per day.
- Maximum PDF size/pages and extraction time.

Keep quotas configurable and communicate them in the UI. Do not rely only on upstream provider throttling.
