# 02 — User Journeys and Screen Map

## 1. Primary journey

```mermaid
flowchart TD
    A[Landing page] --> B[Create account / sign in]
    B --> C[Student profile]
    C --> D[Interests and skill profile]
    D --> E[Project preferences and publication window]
    E --> F[Recommendation request]
    F --> G[Retrieve and rank candidate papers]
    G --> H[Up to six recommended papers]
    H --> I[Paper detail]
    I --> J[Analyse this paper]
    J --> K[Paper analysis]
    K --> L[Generate project blueprint]
    L --> M[Project workspace]
```

## 2. Screen inventory

| Route | Screen | Purpose |
|---|---|---|
| `/` | Landing | Explain the value proposition and invite discovery |
| `/auth/sign-in` | Sign in | Authenticate student |
| `/onboarding/profile` | Academic profile | Current year, degree, institution (optional) |
| `/onboarding/skills` | Skills | Languages, tools, frameworks and proficiency |
| `/onboarding/interests` | Research interests | Domain tags and custom topics |
| `/onboarding/preferences` | Project preferences | Build type, time budget, publication window, resource constraints |
| `/dashboard` | Dashboard | Saved papers, recent recommendations and current projects |
| `/discover` | Discovery form | Adjust topic and filters, run a search |
| `/discover/runs/[runId]` | Recommendation results | Show progress then ranked recommendations |
| `/papers/[paperId]` | Paper detail | Source metadata, abstract, match explanation and access links |
| `/papers/[paperId]/analysis` | Paper analysis | Structured reading notes and evidence references |
| `/projects/new?paperId=...` | Blueprint generation | Configure expected project scope |
| `/projects/[projectId]` | Project workspace | Architecture, roadmap and task tracking |
| `/settings/profile` | Profile settings | Edit student preferences and delete account |

## 3. Onboarding form behaviour

### Step A — Academic context

- Current academic year is a distinct field.
- Degree / branch can be free text with suggested values.
- Institution is optional; institution prestige must not influence ranking.

### Step B — Technical skills

Each skill should use:

- `name` (e.g. Python, C++, React, PyTorch, Linux).
- `category` (language, framework, tool, concept, hardware).
- `proficiency` (learning / basic / comfortable / advanced).
- `last_used_at` optional.

Do not ask students to self-report dozens of skills. Offer common choices and custom entry.

### Step C — Interests

- Multi-select research domains.
- Topic chips for narrower areas.
- Free-text field for unusual topics.
- Allow more than one interest and optionally assign priority.

### Step D — Preferences

- Desired project style: prototype, research reproduction, benchmark, application, tool, system.
- Publication window: last 1 / 2 / 3 / 5 years / any year with recent work prioritised.
- Time available: optional hours/week and duration.
- Resource limits: free-only, local CPU, GPU, cloud budget, hardware availability.
- Team mode: solo / team / either.

## 4. Recommendation card anatomy

Every paper card should make these details easy to scan:

1. Paper title.
2. Author(s), venue or source.
3. Publisher publication date and/or repository first-submitted date, labelled correctly.
4. Topic/domain tags.
5. Student fit label: strong fit / good fit / stretch.
6. Difficulty estimate and one-sentence reason.
7. Buildability signal: code, dataset, method clarity, resource needs and open-access availability, each with evidence status.
8. Why it matches this student.
9. Important prerequisites / skill gaps.
10. Original source link and save action.

Avoid presenting a single opaque `98% match` score. Use a transparent explanation and, optionally, a score breakdown in a details view.

## 5. Result list behaviour

- Default to six items when six eligible candidates exist.
- Prefer a useful mix of strong-fit and stretch papers rather than six near-duplicates.
- Display the applied publication date window and active domains above results.
- Show the provider source label and data retrieval date.
- Provide sorting: best fit, newest publication, easiest to build.
- Provide filters: domain, difficulty, open-access full text, has code, has dataset, venue/preprint status when verified.
- Explain why a paper was excluded only in an advanced filter/debug view; do not overwhelm normal students.

## 6. Paper detail page

Suggested sections:

- Summary in plain English.
- Research question and contribution.
- Original method.
- Data and evaluation.
- Prerequisites.
- Limitations and caveats.
- Reproducibility signals (code/dataset/implementation details found or not found).
- Original source and legal access links.
- `Build a project from this paper` primary action.

Use evidence chips such as `In paper`, `Metadata record`, `Not found in accessible text`, and `AI interpretation`.

## 7. Project blueprint page

Organise the output as a practical document with tabs or anchors:

- Overview.
- What the paper actually proposes.
- Student-friendly adaptation.
- Architecture.
- Tech stack and prerequisites.
- Modules.
- Milestones.
- Dataset and evaluation.
- Risks and limitations.
- Possible extensions.
- References and evidence.

Actions: save blueprint, edit scope, mark milestone complete, export Markdown/PDF in a later phase.

## 8. Loading and error states

- `Searching sources…` — list active sources and progress where known.
- `Merging duplicate records…` — keep status understandable, not technical.
- `Ranking for your profile…` — explain that papers are evaluated for fit.
- `Reading paper…` — indicate whether full text or abstract-only input is available.
- `Generating project plan…` — show the selected paper title.
- Provider unavailable — keep partial results if possible and label source coverage.
- No suitable results — offer to broaden the date window or domains; do not fabricate matches.

## 9. Accessibility and responsive behaviour

- Use semantic `<main>`, `<nav>`, `<form>`, `<article>` and heading hierarchy.
- Make filter chips keyboard-operable.
- Do not use color alone to communicate difficulty or evidence status.
- Do not let all-caps typography dominate long reading sections.
- On mobile, convert filters to a drawer and keep one main action per viewport.
- Respect reduced-motion preferences; brutalist interactions should not rely on animation.
