# 07 — Paper Analysis and Project Generation

## 1. Objective

Turn a selected research paper into a project blueprint without misrepresenting the original research. The platform should distinguish:

1. What the authors actually report.
2. What the accessible text does not establish.
3. What the platform proposes as a student-friendly implementation or extension.

## 2. Input hierarchy

Use the strongest available evidence in this order:

1. Full paper text with section and page references, when access and licence permit processing.
2. Publisher/repository abstract and metadata.
3. Author-provided code and dataset documentation, where linked.
4. Supplementary material, if accessible and permitted.

If only an abstract is available, generate a limited overview and say the detailed implementation blueprint is provisional. Never imply a full-paper analysis occurred when it did not.

## 3. Paper ingestion pipeline

```mermaid
flowchart TD
    A[Selected paper] --> B[Resolve identifiers and source URLs]
    B --> C{Permitted full text available?}
    C -- Yes --> D[Fetch or receive text through allowed method]
    C -- No --> E[Use abstract and metadata only]
    D --> F[Validate file type, size and source]
    F --> G[Extract text and page numbers]
    G --> H[Split by section and token budget]
    E --> I[Create limited-evidence analysis]
    H --> J[Structured analysis]
    J --> K[Evidence audit]
    I --> K
    K --> L[Student-specific project blueprint]
```

## 4. Extraction and chunking

- Accept only supported document types and size limits.
- Validate file magic bytes; do not trust extension or remote content-type header alone.
- Run parsers in an isolated worker with CPU, memory and time limits.
- Extract page number, section heading and text offsets.
- Preserve table captions and references where practical; mark extraction uncertainty.
- Chunk by sections and semantic boundaries rather than arbitrary fixed characters only.
- Store source URL, source version, retrieval time and content hash on extracted text.
- Do not retain full text or PDFs beyond the permitted licence/retention basis.

## 5. Structured research analysis

### A. Paper identity

- Exact title, authors, DOI/arXiv ID and source.
- Publisher and repository dates separately.
- Venue/publication status with evidence or `unknown`.

### B. Research problem

- Problem being addressed.
- Why the problem matters according to the paper.
- Research question or stated objective.

### C. Contribution

- Main proposed contribution.
- What is new relative to the paper's stated baselines or prior work.
- Avoid declaring novelty beyond what the authors claim or the evidence establishes.

### D. Methodology

- Model, algorithm or system design.
- Inputs and outputs.
- Key processing stages.
- Assumptions and dependencies.
- Equations or pseudocode in readable form when useful.

### E. Data and experiments

- Dataset(s) and source.
- Train/validation/test split where specified.
- Baselines.
- Metrics.
- Reported results, with exact units and context.
- Hardware/compute requirements where stated.

### F. Limitations

- Limitations explicitly acknowledged by the authors.
- Limitations inferred by the platform, clearly marked as analysis.
- Missing reproducibility details.

### G. Prerequisites

- Programming languages.
- Concepts and mathematics.
- Frameworks and tools.
- Hardware/compute assumptions.

## 6. Project blueprint structure

The final blueprint should include:

1. **Project title** — concise, not a false claim of author affiliation.
2. **One-paragraph concept** — student-friendly explanation.
3. **Original research summary** — problem, contribution and method.
4. **Build scope** — what the student will implement and what will be simplified.
5. **Research-to-build mapping** — table mapping paper component to prototype module.
6. **System architecture** — components, data flow and trust boundaries.
7. **Tech stack** — justify tools based on the student's current skills and constraints.
8. **Dataset and resources** — exact links and licence/access notes when available.
9. **Module breakdown** — each module's responsibility, input, output and dependency.
10. **Milestones** — sequence with deliverables and exit criteria.
11. **Evaluation plan** — baselines, test cases, metrics and expected evidence.
12. **Skill-gap plan** — concepts to learn before or during implementation.
13. **Risks and limitations** — compute, data, scope, reproducibility and ethical concerns.
14. **Possible extensions** — clearly marked as original student work, not part of the paper.
15. **Evidence references** — paper sections/pages, source URLs and claim map.

## 7. Research-to-build mapping example

| Paper evidence | Student implementation | Classification |
|---|---|---|
| Method uses a two-stage classifier | Implement two processing stages | Faithful core, if text is clear |
| Experiments use a large GPU dataset | Start with a small permitted sample | Student adaptation |
| Paper does not provide a user interface | Build a minimal dashboard | Student-added feature |
| Paper identifies a limitation in generalisation | Add cross-domain tests | Suggested extension |

## 8. Evidence model

Every important claim should include one or more evidence references:

```json
{
  "claim": "The method contains a retrieval stage followed by a classifier.",
  "claim_type": "paper_fact",
  "source_id": "paper_text_chunk_uuid",
  "location": {
    "section": "Methodology",
    "page": 4
  },
  "support_level": "direct"
}
```

Allowed `claim_type` values:

- `paper_fact`
- `metadata_fact`
- `platform_inference`
- `student_adaptation`
- `suggested_extension`

If no evidence exists, the system must state `not found in accessible material` and avoid filling the gap with a plausible guess.

## 9. AI workflow

Use separate structured calls rather than asking one prompt to produce everything:

1. Paper section/metadata extraction.
2. Method and experimental setup extraction.
3. Evidence-backed summary.
4. Prerequisite and feasibility analysis.
5. Project scope generation.
6. Architecture and milestones.
7. Evidence audit and contradiction check.

Each stage should use a versioned schema and store model/provider/version metadata.

## 10. Student-specific adaptation

Consider:

- Current academic year and skill proficiency.
- Preferred framework/language, but avoid forcing an unsuitable stack.
- Available time.
- Solo/team status.
- GPU, cloud, hardware and budget constraints.
- Desired outcome (demo, portfolio, competition, capstone).

The project can be simplified, but the blueprint must show what was changed compared with the paper.

## 11. Reproduction vs prototype labels

Use clear labels:

- **Faithful reproduction attempt:** attempts to reproduce the paper's reported setup and evaluation.
- **Core-method prototype:** implements the central idea with simplified data or scale.
- **Inspired application:** applies an idea from the paper to a new setting.
- **Extension:** adds a new component or experiment beyond the paper.

Never call a small demo a full reproduction unless the stated method, data, setup and evaluation have been reproduced sufficiently.

## 12. Generation quality gate

Before saving a blueprint:

- Validate required fields.
- Check that every paper fact has evidence.
- Check that exact numerical results match source text.
- Check that dataset/code links resolve to source records, not invented URLs.
- Flag unknown compute requirements.
- Confirm all proposed technologies are compatible with the stated architecture.
- Check the total time estimate against the student's selected availability.
- Identify tasks that are estimates rather than facts.

## 13. Copyright and retention

Do not assume that an accessible PDF is licensed for re-hosting. The arXiv API Terms state that arXiv is not the copyright holder for submitted e-prints and restricts serving PDFs/source files from your own servers unless permission or the submitted licence allows it. Default to source-hosted links. Confirm other provider and publisher terms separately. See https://info.arxiv.org/help/api/tou.html.
