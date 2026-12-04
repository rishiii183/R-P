# 06 — Personalised Recommendation Engine

## 1. Purpose

Select papers that match a student's interests **and** that the student has a reasonable chance of understanding and implementing. Recency is a filter/preference, not the only ranking objective.

## 2. Inputs

### Student profile

- Domain / topic interests and priority.
- Degree and current academic year.
- Technical skills and proficiency.
- Domain knowledge level.
- Desired project type.
- Time budget and duration preference.
- Resource constraints (hardware, cloud, paid tools, datasets).
- Preferred publication date window.
- Optional stretch preference.

### Paper record

- Title, abstract, keywords and taxonomy.
- Publisher and repository dates separately.
- Venue / publication type / preprint signal where verifiable.
- Method, task and domain inferred from paper text.
- Prerequisites inferred from method and implementation requirements.
- Data / code / model availability signals with source URLs.
- Compute / hardware requirements when stated.
- Reproducibility information.
- Metadata and full-text evidence quality.

## 3. Retrieval should happen before ranking

Build several short provider queries from profile topics. For example:

- Main interest: `large language model prompt injection detection`.
- Adjacent concepts: `indirect prompt injection`, `LLM input filtering`, `retrieval-augmented generation security`.
- Build-oriented query: `benchmark dataset implementation prompt injection defense`.

Use controlled query expansion. Do not let the LLM generate dozens of unbounded queries. Limit each run to a configurable number of queries and providers.

## 4. Hard filters vs soft ranking

### Hard filters

Apply only constraints that the student explicitly selected or that are necessary for valid results:

- Publication/repository date window, with field-specific interpretation.
- Included domains or excluded domains.
- Publication types if explicitly requested.
- Full-text availability only if selected as a must-have.
- Language if reliably known and selected.

Do not hard-filter by academic year alone. A first-year student may want a stretch paper; a final-year student may want a simpler prototype.

### Soft ranking

Initial proposed weights:

| Signal | Weight | What it measures |
|---|---:|---|
| Interest / semantic relevance | 30% | Similarity between student topics and paper title/abstract/keywords |
| Skill and prerequisite fit | 20% | Whether required concepts/tools match current skills or realistic learning gap |
| Buildability / reproducibility | 20% | Clear method, data/code availability, testability and implementation detail |
| Project preference fit | 10% | Match with desired project style, solo/team, duration and constraints |
| Freshness | 10% | Relative preference within selected date window |
| Evidence/access quality | 10% | Availability of usable text, metadata confidence and source reliability |

These weights are hypotheses for the first version. Calibrate them using user feedback and labelled examples. Do not present the formula as scientifically validated.

## 5. Scoring approach

Use a hybrid, interpretable pipeline:

1. **Lexical retrieval:** provider search using topic phrases and synonyms.
2. **Metadata filtering:** date, type, domain and basic requirements.
3. **Semantic similarity:** embeddings of student preference profile and title/abstract/keywords.
4. **Feature extraction:** an LLM or rule set extracts method, prerequisites, data, code and resource requirements into a validated schema.
5. **Feature scoring:** deterministic code scores skill fit, project constraints and buildability.
6. **Re-ranking:** combine scores and produce a short reason.
7. **Diversity pass:** reduce duplicates and over-concentration in one subtopic.

Use AI for semantic interpretation and explanation, but keep the final weighted calculation deterministic and testable.

## 6. Difficulty and skill-gap estimate

Recommended labels:

- **Accessible:** most prerequisites match the student's existing skills.
- **Intermediate:** a manageable number of new concepts/tools are needed.
- **Advanced:** substantial technical prerequisites, compute or research-method knowledge required.
- **Stretch:** potentially valuable but requires a deliberate learning phase.

Store difficulty as an estimate with the factors that drove it. Avoid presenting difficulty as an objective fact from the paper.

Skill gap output should contain:

- Required skill/concept.
- Student's current proficiency.
- Gap level.
- Why the skill is needed.
- Suggested prerequisite learning outcome (not necessarily a specific paid course).

## 7. Buildability signals

Score each separately:

- Method clearly described?
- Dataset identified and accessible?
- Code repository linked?
- Baseline available?
- Metrics defined?
- Compute requirements within student's constraints?
- Can a smaller educational prototype test the main idea?

A missing signal is `unknown`, not automatically `false`. Distinguish `not found in inspected source` from `confirmed unavailable`.

## 8. Freshness score

Use normalized dates from the source model. Do not use arXiv's repository first-submission date as if it were publisher publication date.

A simple freshness function can decay with age inside the chosen window. Keep the date window configurable. The paper must pass the user's date filter before freshness contributes to soft ranking.

## 9. Selecting six papers

- Return up to six results.
- First, rank by composite fit score.
- Then apply diversity constraints, such as limiting near-identical papers from the same work group or narrow subtopic.
- Include a mix such as four strong fits and up to two stretch candidates when such candidates exist.
- If only three papers meet minimum quality, return three and explain why.
- Provide `why_recommended`, `prerequisites`, `buildability_summary` and `important_caveat` for each result.

## 10. Recommendation explanation format

Example shape:

```json
{
  "fit_label": "good_fit",
  "difficulty": "intermediate",
  "why_recommended": [
    "Matches the student's interest in application security.",
    "The main prototype can be built with Python and an API service."
  ],
  "skill_gaps": [
    {
      "skill": "Transformer attention mechanisms",
      "current_level": "basic",
      "gap": "medium",
      "reason": "Needed to understand the model behaviour discussed in the method."
    }
  ],
  "buildability": {
    "method_clarity": "partial",
    "dataset": "not_found",
    "code": "found",
    "compute": "unknown"
  },
  "caveat": "The paper's full experimental setup needs to be inspected before claiming reproduction."
}
```

## 11. Cold-start handling

If the student has no profile:

- Ask a very small set of questions: degree/year, interests, skill comfort, project type and date window.
- Offer common domain choices and free text.
- Do not require institution name or personal identity information.
- Provide a default broad search only after the user has given at least one meaningful interest.

## 12. Feedback loop

Collect explicit feedback:

- Relevant / not relevant.
- Too easy / right level / too difficult.
- Would consider building / not interested.
- Reason for rejection (topic, skill gap, resource, paper quality, age).

Use feedback to improve weights and query expansion. Do not silently train on private profiles; document data use and obtain required consent.

## 13. Evaluation

Build a human-labelled test set of student profiles and papers. Track:

- Precision@6 and Recall@K where labels exist.
- NDCG@6 for ranking quality.
- Skill-fit agreement with human reviewers.
- Feasibility rating by students/mentors.
- Duplicate rate in top six.
- Date correctness.
- Source/identifier correctness.

Do not claim a recommendation model is accurate until it has been evaluated on representative data.
