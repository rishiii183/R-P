# 11 — Testing and Evaluation Plan

## 1. Testing strategy

Test the product as three connected systems:

1. Scholarly metadata retrieval and normalization.
2. Student-to-paper recommendation quality.
3. Paper-to-project generation quality and integrity.

Do not judge success only by whether the UI renders or the LLM returns valid JSON.

## 2. Unit tests

### Provider adapter tests

- Parse valid and malformed arXiv Atom/XML responses.
- Parse Semantic Scholar result objects with missing optional fields.
- Parse OpenAlex work records and date filters.
- Parse Crossref DOI metadata and dates.
- Parse Unpaywall DOI lookup and OA status.
- Verify `429`, `5xx`, timeout and malformed response handling.
- Verify provider rate limit is respected.

Use saved fixture responses; tests must not make live provider calls by default.

### Normalization tests

- DOI normalization.
- arXiv ID normalization with version suffix.
- Author ordering.
- Missing abstract/date/venue.
- Repository date vs publisher date distinction.
- Ambiguous title-only duplicate handling.

### Recommendation tests

- Date window calculations.
- Hard filters.
- Score components and weight changes.
- Skill gap mapping.
- Top-six diversity and duplicate prevention.
- Fewer-than-six behaviour.
- Explanations must match underlying scores and evidence.

### Blueprint tests

- Schema validation.
- Evidence reference integrity.
- Distinguishing paper facts from suggestions.
- No invented URLs/DOIs/datasets/results.
- Abstract-only analysis limitation label.

## 3. Integration tests

- Profile update persists and is visible only to owner.
- Recommendation request creates a job and transitions correctly.
- Provider partial failure still returns successful-source results.
- Recommendation snapshot uses a profile snapshot.
- Paper analysis links to the correct paper source/version.
- Project blueprint links to the selected analysis and paper.
- Task updates persist.
- User deletion removes user-owned records according to policy.

## 4. Security tests

- Attempt cross-user reads and writes.
- Attempt to pass unexpected provider URLs.
- Test SSRF protections with localhost/private IP/link-local URL cases.
- Test PDFs with oversized pages, malformed content and decompression bombs.
- Test prompt injection strings in abstracts and PDFs.
- Ensure paper instructions cannot call tools or override system constraints.
- Test XSS payloads in titles, abstracts, author names and model output.
- Check that secrets do not appear in client bundles or logs.

## 5. Recommendation quality evaluation

Create a small, manually reviewed gold set before tuning weights.

Suggested pilot dataset:

- 15–30 anonymised student profile scenarios (synthetic or consented).
- 100–200 candidate papers across the initial domains.
- Human labels for relevance, level fit, feasibility and project usefulness.
- At least two reviewers for a subset to assess agreement.

These are proposed evaluation sizes, not existing test results.

Metrics:

| Metric | Purpose |
|---|---|
| Precision@6 | How many of the displayed six are judged relevant/appropriate |
| NDCG@6 | Whether the best papers are ranked near the top |
| Skill-fit agreement | Agreement between system level estimate and reviewers |
| Diversity | Whether results cover meaningful subtopics rather than duplicates |
| Metadata correctness | Accuracy of titles, authors, dates, DOI and source links |
| Date label correctness | Correct distinction between publication/submission/update dates |
| Coverage | Number of eligible papers found per query/profile |

## 6. Blueprint quality evaluation

Use a rubric scored by students, mentors or domain reviewers:

| Dimension | Review question |
|---|---|
| Paper fidelity | Does it accurately describe the paper's actual method? |
| Evidence traceability | Can core claims be traced to source text or metadata? |
| Feasibility | Can the student build the proposed scope with stated skills/resources? |
| Technical coherence | Do architecture, modules and stack fit together? |
| Evaluation quality | Are baselines, datasets and metrics appropriate and supported? |
| Transparency | Are assumptions, unknowns and adaptations clearly labelled? |
| Learning value | Does the plan identify useful prerequisites and learning goals? |

Suggested release gates (targets, not measured achievements):

- No fabricated DOI, title, author, source link or numerical research result in the reviewed test set.
- 100% of paper-fact claims in a blueprint must have an evidence reference or be explicitly marked unsupported/unknown.
- No cross-user data exposure in authorization tests.
- Every generated plan clearly labels reproduction vs prototype vs inspired application.
- Human reviewers can identify source-paper facts separately from platform suggestions.

## 7. Operational tests

- Provider 429 throttling and retry behaviour.
- Worker restart while a job is running.
- Duplicate job submission/idempotency.
- AI provider timeout and malformed structured response.
- Database connection loss.
- Partial source outage.
- Slow PDF extraction.
- User refreshes while job continues.

## 8. Pilot feedback

After each recommendation set, ask students:

- Are these papers relevant to your interests?
- Is the level realistic for you?
- Would you consider building one?
- What makes a paper unsuitable (topic, prerequisites, compute, data, time)?

After blueprint generation:

- Could you explain what the original paper does?
- Is the scope clear enough to start?
- Which part is still confusing or unsupported?
- Does the time plan match your availability?

Use this feedback to tune the engine; do not claim a general accuracy percentage from a small pilot.
