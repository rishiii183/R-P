# 01 — Product Requirements Document (PRD)

## 1. Product summary

**Working title:** Research-to-Project  
**Category:** Research discovery, student project planning and academic productivity  
**Primary user:** Undergraduate computer science / IT student  
**Core outcome:** A student receives a short, relevant list of research papers and can turn one selected paper into a realistic, source-grounded prototype plan.

The platform is not an academic search engine replacement and is not a one-click paper-to-code generator. It is a guided decision and planning tool between academic research and student implementation.

## 2. Problem statement

Students often struggle with four connected problems:

1. They do not know which research papers are relevant to their interests and current ability.
2. Scholarly search results do not explain whether a paper is realistic for a student at a particular academic stage.
3. Research papers can be difficult to understand, especially when they assume prior technical knowledge.
4. Students may understand a paper's abstract but not know how to translate its method into modules, tasks, datasets, experiments and a working prototype.

## 3. Product vision

Make research actionable. Help a student move from **I am interested in this field** to **I know which paper to study and what I can build from it**.

Suggested positioning:

> Find research you can actually build.

## 4. Goals

### MVP goals

- Collect a structured student profile.
- Search multiple scholarly sources using profile-derived queries.
- Return up to six recent, relevant and feasible papers.
- Explain why each paper was selected and what prerequisites it requires.
- Let a student inspect and save a paper.
- Generate a structured project blueprint for a selected paper.
- Keep paper metadata, publication dates and generated claims traceable to sources.

### Non-goals for MVP

- Full academic citation manager.
- Automated literature review across hundreds of papers.
- Autonomous code execution or deployment.
- Guaranteed faithful reproduction of a paper's results.
- Social network, public project marketplace or team matching.
- All-university/all-discipline coverage.
- Complete codebase generation as the main product promise.

## 5. Target users and initial scope

### Primary persona: undergraduate builder

- Currently studying in an undergraduate programme.
- Has an academic year or semester level.
- Has one or more technical interests.
- Knows some programming tools but may not know advanced research methods.
- Wants a project for learning, a portfolio, a competition, a lab or a capstone.

### Initial supported domains

1. Artificial intelligence and machine learning.
2. Cybersecurity and privacy.
3. Software engineering and developer tools.
4. Data science and information retrieval.
5. Adjacent computing topics as provider coverage permits.

Keep the domain taxonomy configurable. Do not hard-code the application to only these areas.

## 6. Student profile requirements

The onboarding should collect only information that materially improves paper matching.

| Field | Required? | Notes |
|---|---|---|
| Display name | Optional | Do not require legal name |
| University / institution | Optional | Useful for context, not ranking by prestige |
| Degree / branch | Required for first recommendation | Example: B.Tech CSE |
| Current academic year | Required | 1st / 2nd / 3rd / 4th / postgraduate / other |
| Interests | Required | Multi-select domains and free-text topics |
| Skills | Required | Language, framework, tool and proficiency |
| Domain knowledge | Required | Beginner / familiar / intermediate / advanced, plus optional notes |
| Project preference | Required | Research prototype, practical application, benchmark, tool, system, etc. |
| Preferred publication window | Required with default | Default: last 2 years; user can change it |
| Time available | Optional but useful | Hours per week and desired project duration |
| Team preference | Optional | Solo / team / either |
| Resource constraints | Optional | Free-only, local GPU available, cloud available, hardware limits |

**Terminology clarification:** capture the student's current academic year separately from the preferred research publication year/window. Do not overload one `year` field with both meanings.

## 7. Main user stories

- As a student, I can build a profile so the system understands my academic level and skills.
- As a student, I can select domains and preferences so recommendations reflect what I want to build.
- As a student, I can request fresh recommendations and see the date range used.
- As a student, I can see paper title, authors, source, publication/preprint dates, abstract, links and access status.
- As a student, I can see why each paper matches my profile and what makes it difficult.
- As a student, I can distinguish a beginner-friendly paper from a stretch option.
- As a student, I can open the paper's source page or legally available PDF.
- As a student, I can generate a project blueprint from a selected paper.
- As a student, I can see which blueprint statements are derived from the paper and which are proposed extensions.
- As a student, I can save a paper and track project tasks.

## 8. MVP functional requirements

### FR-01 — Authentication

- Sign up and sign in using Supabase Auth.
- Support email/password or magic link initially.
- Protect private profile, recommendation and project records.

### FR-02 — Profile onboarding

- Multi-step form with validation and save/resume support.
- Store skills and interests as structured values, not one giant free-text prompt.
- Allow profile edits after onboarding.

### FR-03 — Paper discovery

- Build keyword queries from selected domains and free-text interests.
- Retrieve metadata from configured provider adapters.
- Normalize provider responses to a common schema.
- De-duplicate records across providers.
- Apply publication-window filters while preserving provider-specific date semantics.

### FR-04 — Personalised ranking

- Rank candidate papers by relevance, skill fit, buildability, preference fit, freshness and evidence/access.
- Provide a concise reason for each recommendation.
- Provide prerequisites and difficulty as estimates with explanations.
- Return fewer than six if fewer qualify; never pad with irrelevant records.

### FR-05 — Paper detail

- Show source, title, abstract, author list, dates and identifiers.
- Show a publisher landing page and, where available, a source-hosted open-access link.
- Indicate preprint / peer-reviewed publication status only when evidence supports it.
- Show metadata provenance and retrieval timestamp.

### FR-06 — Paper analysis

- Extract content from a permitted accessible full text, or use the abstract and metadata with an explicit limitation notice.
- Identify research problem, contribution, method, data, experiments, metrics, limitations and prerequisites.
- Store page/section references where available.

### FR-07 — Project blueprint

- Generate an implementation plan tailored to the student's skills and constraints.
- Separate original-paper method from student-friendly adaptation and new suggestions.
- Include architecture, modules, milestones, data, tools, testing and extensions.
- Require user confirmation before moving to code generation in a later phase.

### FR-08 — Saved papers and project workspace

- Save and unsave papers.
- Create a project from a paper.
- Track tasks and status.

## 9. Quality requirements

- Every displayed bibliographic fact must have a source record.
- Every generated methodological claim must be traceable to paper text or labelled as an inference/suggestion.
- API provider failure must not silently produce fabricated results.
- A job must expose pending / processing / complete / failed states.
- Search results should be cached to reduce upstream API load.
- The UI must work on desktop and mobile widths.
- Accessibility: keyboard focus, visible labels, sufficient contrast, semantic headings and reduced-motion support.

## 10. Success metrics

Track these as measured product metrics; do not assume results in advance.

- Onboarding completion rate.
- Recommendation request completion rate.
- Percentage of users who open a recommended paper.
- Percentage who save a paper.
- Percentage who generate a blueprint after paper selection.
- Student-rated relevance of recommended papers.
- Student-rated feasibility and usefulness of generated blueprints.
- Metadata error rate and duplicate rate.
- Unsupported-claim rate in paper analysis and project plans.

## 11. MVP acceptance criteria

The MVP is ready for a pilot when:

1. A new student can complete onboarding and update the profile.
2. A recommendation request searches at least two configured scholarly sources.
3. Every displayed paper contains stable identifiers or a source URL and provenance.
4. Duplicate versions/records are grouped or visibly linked.
5. Dates are labelled correctly (publisher publication date vs repository submission date).
6. The result list contains up to six ranked papers and explains the fit.
7. A selected paper produces a structured blueprint with grounded citations or explicit unavailable-evidence labels.
8. Users cannot access another user's private records.
9. Failed API or AI jobs show a recoverable error state.
10. The system does not re-host PDFs without documented rights or permission.
