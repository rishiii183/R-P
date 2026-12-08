"""Deterministic, level-aware paper ranking and research-vocabulary engine."""

from __future__ import annotations

import re
from datetime import date

from app.api.v1.schemas import MeResponse, SkillProficiency
from app.providers.models import CanonicalPaper, SearchQuery
from app.recommendation.schemas import (
    BuildabilitySignals,
    DateWindow,
    DifficultyEstimate,
    FitLabel,
    PaperGenre,
    RecommendationRunRequest,
    RecommendedPaperOut,
    ScoreBreakdown,
    SignalStatus,
    SkillGapItem,
    VocabularyTerm,
)

# Proposed initial weights from docs/06_RECOMMENDATION_ENGINE.md
WEIGHT_INTEREST = 0.30
WEIGHT_SKILL = 0.20
WEIGHT_BUILDABILITY = 0.20
WEIGHT_PREFERENCE = 0.10
WEIGHT_FRESHNESS = 0.10
WEIGHT_EVIDENCE = 0.10

TOKEN_RE = re.compile(r"[a-z0-9]{2,}")
MATH_NOTATION_RE = re.compile(
    r"(\$[^$]+\$|\\(?:mathcal|mathbb|frac|sum|prod)|o\([a-z0-9^]+\))", re.IGNORECASE
)

# Deep-prerequisite domain gates: (label, required_tier, keywords, gap_reason, learning_outcome)
DEEP_DOMAIN_GATES: list[tuple[str, int, tuple[str, ...], str, str]] = [
    (
        "Quantum Mechanics & Quantum Computing Theory",
        4,
        (
            "hilbert space",
            "hamiltonian",
            "density matrix",
            "surface code",
            "quantum error correction",
            "decoherence",
            "non-abelian",
            "bloch sphere",
            "entanglement entropy",
            "unitary operator",
            "schrodinger",
        ),
        "Requires multi-year linear algebra and quantum mechanics foundations.",
        "Start with an introductory quantum computing tutorial or Qiskit simulator primer.",
    ),
    (
        "Advanced Cryptography & Proof Systems",
        4,
        (
            "zero-knowledge",
            "zk-snark",
            "zk-stark",
            "lattice-based",
            "learning with errors",
            "homomorphic encryption",
            "post-quantum",
            "pairing-based",
            "elliptic curve",
            "oblivious transfer",
        ),
        "Requires upper-division number theory, abstract algebra, and formal security proofs.",
        "Start with applied cryptography basics (hashing, TLS, symmetric/asymmetric APIs).",
    ),
    (
        "Formal Multi-Agent & Game Theory",
        3,
        (
            "nash equilibrium",
            "markov perfect",
            "pomdp",
            "regret bound",
            "bayesian game",
            "stochastic differential",
            "convergence proof",
            "asymptotic bound",
            "lower bound",
            "theorem",
            "lemma",
        ),
        "Heavy reliance on formal proofs, probability theory, and game-theoretic equilibrium math.",
        "Start with applied multi-agent tool-calling frameworks before equilibrium theory.",
    ),
    (
        "Quantum Programming / Simulation Basics",
        2,
        ("qiskit", "quantum circuit", "qubit", "quantum gate", "quantum simulator", "cirq"),
        "Uses quantum circuit abstractions that can be simulated in Python.",
        "Review basic vector/matrix multiplication and Python Qiskit tutorials.",
    ),
]

# Lightweight concept keywords mapped to expected student skills
CONCEPT_REQUIREMENTS: list[tuple[str, tuple[str, ...], str]] = [
    (
        "Python & ML tooling",
        ("python", "pytorch", "tensorflow", "scikit", "neural", "transformer", "llm"),
        "Needed to implement and evaluate the paper's learning pipeline.",
    ),
    (
        "Transformers / NLP",
        ("transformer", "attention", "llm", "language model", "rag", "prompt", "token"),
        "Needed to understand the model architecture and prompt/retrieval mechanics.",
    ),
    (
        "Security & threat modelling",
        ("injection", "attack", "adversarial", "vulnerability", "malware", "encryption", "privacy"),
        "Needed to reproduce security evaluation cases safely.",
    ),
    (
        "Graph / systems engineering",
        ("graph", "distributed", "compiler", "static analysis", "kernel", "database"),
        "Needed to build the underlying system or analysis pipeline.",
    ),
    (
        "GPU / heavy compute",
        (
            "pretraining",
            "pre-training",
            "billion parameters",
            "multi-gpu",
            "a100",
            "h100",
            "cluster",
        ),
        "Paper mentions large-scale training that may exceed free-tier compute.",
    ),
]

# Plain-English research vocabulary primer dictionary for beginners
VOCABULARY_GLOSSARY: list[tuple[str, tuple[str, ...], str]] = [
    (
        "Prompt Injection",
        ("prompt injection",),
        (
            "Untrusted input text that tricks an LLM into ignoring its system rules "
            "or running unintended actions."
        ),
    ),
    (
        "Retrieval-Augmented Generation (RAG)",
        ("retrieval-augmented", "rag"),
        (
            "Fetching relevant external documents first and feeding them to an LLM "
            "so answers stay grounded."
        ),
    ),
    (
        "Multi-Agent Teaming",
        ("multi-agent", "agent teaming", "agentic"),
        (
            "Multiple specialized AI agents collaborating or checking each other's "
            "work to solve a task."
        ),
    ),
    (
        "Zero-Knowledge Proof (ZKP)",
        ("zero-knowledge", "zk-snark", "zk-stark"),
        "A cryptographic method to prove a statement is true without revealing the secret inputs.",
    ),
    (
        "Post-Quantum / Lattice Cryptography",
        ("post-quantum", "lattice-based", "learning with errors"),
        (
            "Encryption schemes designed to resist attacks from future quantum computers "
            "using hard grid/lattice math."
        ),
    ),
    (
        "Qubit & Quantum Gate",
        ("qubit", "quantum gate", "quantum circuit"),
        (
            "The quantum equivalent of a classical bit (can exist in superposition) "
            "manipulated by reversible logic gates."
        ),
    ),
    (
        "Quantum Error Correction / Surface Code",
        ("quantum error correction", "surface code", "decoherence"),
        (
            "Techniques that protect fragile quantum states from noise by spreading "
            "information across many physical qubits."
        ),
    ),
    (
        "Hamiltonian / Hilbert Space",
        ("hamiltonian", "hilbert space", "density matrix"),
        (
            "Core mathematical structures from quantum mechanics describing a system's "
            "energy and state space."
        ),
    ),
    (
        "Nash / Markov Equilibrium",
        ("nash equilibrium", "markov perfect", "pomdp"),
        (
            "A mathematical state in multi-agent games where no agent gains by "
            "unilaterally changing its strategy."
        ),
    ),
    (
        "Benchmark / Evaluation Suite",
        ("benchmark", "evaluation suite", "dataset"),
        (
            "A standardized set of test inputs and scoring metrics used to compare "
            "different systems fairly."
        ),
    ),
    (
        "LoRA / Quantization",
        ("lora", "quantized", "quantization"),
        (
            "Memory-saving techniques that let large AI models be fine-tuned or run "
            "on modest consumer GPUs."
        ),
    ),
    (
        "Survey / Tutorial Paper",
        ("survey", "tutorial", "primer", "review"),
        (
            "An overview paper that summarizes a field and explains key concepts—"
            "ideal for getting started."
        ),
    ),
]

SURVEY_HINTS = (
    "survey",
    "tutorial",
    "primer",
    "overview",
    "taxonomy",
    "introduction to",
    "guide to",
)
BENCHMARK_HINTS = ("benchmark", "dataset", "corpus", "evaluation suite", "leaderboard")
APPLIED_HINTS = (
    "open-source",
    "open source",
    "github.com",
    "toolkit",
    "library",
    "framework",
    "sdk",
    "api",
    "prototype",
    "web application",
)
THEORY_HINTS = (
    "theorem",
    "lemma",
    "proof",
    "lower bound",
    "asymptotic",
    "axiomatic",
    "existence of",
    "convergence bound",
)

CODE_HINTS = (
    "github.com",
    "gitlab.com",
    "huggingface.co",
    "code is available",
    "open-source",
    "open source",
)
DATASET_HINTS = ("dataset", "benchmark", "corpus", "eval", "evaluation suite")
METHOD_HINTS = (
    "architecture",
    "pipeline",
    "algorithm",
    "framework",
    "approach",
    "method",
    "two-stage",
)
HEAVY_COMPUTE_HINTS = ("billion", "a100", "h100", "tpu", "multi-gpu", "large-scale pretraining")
LIGHT_COMPUTE_HINTS = (
    "lightweight",
    "cpu",
    "lora",
    "quantized",
    "small",
    "efficient",
    "zero-shot",
    "simulator",
)

PROFICIENCY_SCORE: dict[SkillProficiency, float] = {
    "learning": 0.35,
    "basic": 0.55,
    "comfortable": 0.85,
    "advanced": 1.0,
}


def _tokenize(text: str) -> set[str]:
    return set(TOKEN_RE.findall(text.lower()))


def compute_student_readiness_tier(me: MeResponse) -> int:
    """Estimate student research readiness tier (1=Explorer .. 4=Specialist)."""
    year = me.profile.academic_year if me.profile else 2
    level = me.profile.domain_knowledge_level if me.profile else "familiar"

    base = 1 if year <= 1 else (2 if year == 2 else (3 if year == 3 else 4))
    level_adj = {
        "beginner": -1,
        "familiar": 0,
        "intermediate": 1,
        "advanced": 2,
    }.get(level, 0)

    strong_skills = sum(1 for s in me.skills if s.proficiency in ("comfortable", "advanced"))
    skill_bonus = 1 if strong_skills >= 4 else 0

    tier = max(1, min(4, base + level_adj + skill_bonus))
    if level == "beginner" and year <= 1:
        return 1
    return tier


def _detect_paper_genre(text: str) -> PaperGenre:
    if any(h in text for h in SURVEY_HINTS):
        return "survey_tutorial"
    if any(h in text for h in BENCHMARK_HINTS):
        return "benchmark_dataset"
    if any(h in text for h in APPLIED_HINTS):
        return "applied_tool"
    if sum(1 for h in THEORY_HINTS if h in text) >= 2:
        return "theory_proof"
    return "general"


def _extract_vocabulary_primer(text: str) -> list[VocabularyTerm]:
    terms: list[VocabularyTerm] = []
    for term_label, patterns, explanation in VOCABULARY_GLOSSARY:
        if any(pat in text for pat in patterns):
            terms.append(VocabularyTerm(term=term_label, plain_explanation=explanation))
        if len(terms) >= 5:
            break
    return terms


def _assess_paper_complexity(
    paper: CanonicalPaper,
) -> tuple[int, PaperGenre, list[tuple[str, int, str, str]], list[VocabularyTerm]]:
    text = f"{paper.title} {paper.abstract or ''}".lower()
    genre = _detect_paper_genre(text)
    vocab = _extract_vocabulary_primer(text)

    matched_gates: list[tuple[str, int, str, str]] = []
    max_required_tier = 1

    for label, req_tier, keywords, reason, outcome in DEEP_DOMAIN_GATES:
        if any(kw in text for kw in keywords):
            matched_gates.append((label, req_tier, reason, outcome))
            if req_tier > max_required_tier:
                max_required_tier = req_tier

    # Theory-proof genre or heavy math notation raises complexity floor
    math_hits = len(MATH_NOTATION_RE.findall(paper.abstract or ""))
    if genre == "theory_proof" or math_hits >= 3:
        max_required_tier = max(max_required_tier, 3)
    elif genre in ("survey_tutorial", "applied_tool", "benchmark_dataset") and not matched_gates:
        max_required_tier = max(1, max_required_tier)
    elif paper.abstract and max_required_tier == 1:
        # Standard empirical research paper without deep math gates -> Tier 2
        max_required_tier = 2

    # Surveys/tutorials soften an otherwise Tier-4 domain by 1 tier for reading purposes
    if genre == "survey_tutorial" and max_required_tier >= 3:
        max_required_tier -= 1

    return max_required_tier, genre, matched_gates, vocab


def compute_date_window(years: int, *, today: date | None = None) -> DateWindow:
    """Compute inclusive date window ending today."""
    end = today or date.today()
    try:
        start = end.replace(year=end.year - years)
    except ValueError:
        start = end.replace(year=end.year - years, day=28)
    return DateWindow(from_date=start, to_date=end)


def build_search_queries(
    me: MeResponse,
    req: RecommendationRunRequest,
    date_window: DateWindow,
) -> list[SearchQuery]:
    """Generate a bounded set (1-4) of scholarly search queries adapted to student readiness."""
    readiness = compute_student_readiness_tier(me)
    queries: list[str] = []

    if req.topic_override and req.topic_override.strip():
        queries.append(req.topic_override.strip())

    sorted_interests = sorted(me.interests, key=lambda i: i.priority)
    selected_domains = set(req.domains)

    for interest in sorted_interests:
        if selected_domains and interest.domain not in selected_domains:
            continue
        topic = interest.topic.strip()
        if topic and topic.lower() not in {q.lower() for q in queries}:
            queries.append(topic)
        if len(queries) >= 3:
            break

    if not queries and req.domains:
        queries.append(" ".join(d.replace("_", " ") for d in req.domains[:2]))

    if not queries:
        queries.append("computer science software engineering machine learning")

    # For Tier 1-2 students, proactively add an accessible survey/tutorial/tool query
    if readiness <= 2 and queries:
        primary = queries[0]
        accessible_q = f"{primary} tutorial survey implementation"
        if accessible_q.lower() not in {q.lower() for q in queries}:
            queries.append(accessible_q)
    elif len(queries) == 1:
        queries.append(f"{queries[0]} benchmark implementation")

    return [
        SearchQuery(
            query_text=q,
            date_from=date_window.from_date,
            date_to=date_window.to_date,
            max_results=15,
        )
        for q in queries[:4]
    ]


def _effective_paper_date(paper: CanonicalPaper) -> date | None:
    if paper.publisher_publication_date is not None:
        return paper.publisher_publication_date
    if paper.first_submitted_at is not None:
        return paper.first_submitted_at.date()
    if paper.publication_year is not None:
        return date(paper.publication_year, 1, 1)
    return None


def passes_hard_filters(
    paper: CanonicalPaper,
    *,
    date_window: DateWindow,
    include_preprints: bool,
    must_have_open_access_full_text: bool,
) -> bool:
    """Apply explicit student hard constraints."""
    if not paper.title.strip():
        return False

    if not include_preprints and paper.is_preprint is True:
        return False

    if must_have_open_access_full_text and (
        paper.open_access_status != "open_access" or not paper.oa_pdf_url
    ):
        return False

    eff_date = _effective_paper_date(paper)
    return eff_date is None or (date_window.from_date <= eff_date <= date_window.to_date)


def _detect_buildability(paper: CanonicalPaper) -> tuple[BuildabilitySignals, float]:
    text = f"{paper.title} {paper.abstract or ''}".lower()

    method_clarity: SignalStatus = (
        "found"
        if paper.abstract and any(h in text for h in METHOD_HINTS)
        else ("partial" if paper.abstract else "unknown")
    )
    dataset: SignalStatus = (
        "found"
        if any(h in text for h in DATASET_HINTS)
        else ("not_found" if paper.abstract else "unknown")
    )
    code: SignalStatus = (
        "found"
        if any(h in text for h in CODE_HINTS)
        else ("not_found" if paper.abstract else "unknown")
    )

    if any(h in text for h in HEAVY_COMPUTE_HINTS):
        compute: SignalStatus = "partial"
    elif any(h in text for h in LIGHT_COMPUTE_HINTS):
        compute = "found"
    else:
        compute = "unknown"

    open_access: SignalStatus = (
        "found"
        if paper.open_access_status == "open_access" or bool(paper.oa_pdf_url)
        else ("not_found" if paper.open_access_status == "closed" else "unknown")
    )

    signals = BuildabilitySignals(
        method_clarity=method_clarity,
        dataset=dataset,
        code=code,
        compute=compute,
        open_access=open_access,
    )

    score = 0.25
    if method_clarity == "found":
        score += 0.25
    elif method_clarity == "partial":
        score += 0.12
    if dataset == "found":
        score += 0.15
    if code == "found":
        score += 0.20
    if compute == "found":
        score += 0.10
    elif compute == "partial":
        score -= 0.05
    if open_access == "found":
        score += 0.10

    return signals, max(0.0, min(1.0, score))


def _evaluate_skills_and_readiness(
    paper: CanonicalPaper,
    me: MeResponse,
    *,
    student_tier: int,
    paper_tier: int,
    paper_genre: PaperGenre,
    matched_gates: list[tuple[str, int, str, str]],
) -> tuple[float, list[SkillGapItem], bool]:
    text = f"{paper.title} {paper.abstract or ''}".lower()
    student_skills = {s.name.strip().lower(): s for s in me.skills}
    gaps: list[SkillGapItem] = []
    heavy_compute = any(h in text for h in HEAVY_COMPUTE_HINTS)

    # Record deep-domain prerequisite gaps whenever paper exceeds student readiness
    for label, req_tier, reason, outcome in matched_gates:
        if req_tier > student_tier:
            gaps.append(
                SkillGapItem(
                    skill=label,
                    current_level=f"tier_{student_tier}",
                    gap="high" if (req_tier - student_tier) >= 2 else "medium",
                    reason=reason,
                    learning_outcome=outcome,
                )
            )

    matched_concepts = 0.0
    total_concepts = 0

    for label, keywords, reason in CONCEPT_REQUIREMENTS:
        if not any(kw in text for kw in keywords):
            continue
        total_concepts += 1

        best_prof: SkillProficiency | None = None
        for skill_name, skill_obj in student_skills.items():
            if any(kw in skill_name or skill_name in kw for kw in keywords) and (
                best_prof is None
                or PROFICIENCY_SCORE[skill_obj.proficiency] > PROFICIENCY_SCORE[best_prof]
            ):
                best_prof = skill_obj.proficiency

        if label == "GPU / heavy compute":
            has_gpu = bool(
                me.preferences
                and (
                    me.preferences.hardware_constraints.gpu_available
                    or me.preferences.hardware_constraints.cloud_available
                )
            )
            if not has_gpu:
                gaps.append(
                    SkillGapItem(
                        skill=label,
                        current_level="none",
                        gap="high",
                        reason=reason,
                        learning_outcome="Scope down to a small sample or CPU/LoRA prototype.",
                    )
                )
            else:
                matched_concepts += 1.0
            continue

        if best_prof is None:
            gaps.append(
                SkillGapItem(
                    skill=label,
                    current_level="none",
                    gap="medium",
                    reason=reason,
                    learning_outcome=f"Review core concepts of {label} before implementing.",
                )
            )
        elif PROFICIENCY_SCORE[best_prof] < 0.7:
            matched_concepts += 0.5
            gaps.append(
                SkillGapItem(
                    skill=label,
                    current_level=best_prof,
                    gap="low",
                    reason=reason,
                    learning_outcome=f"Build a small warm-up exercise using {label}.",
                )
            )
        else:
            matched_concepts += 1.0

    skill_score = (
        max(0.15, min(1.0, matched_concepts / total_concepts))
        if total_concepts > 0
        else (0.65 if me.skills else 0.50)
    )

    # Apply Readiness Gap Realism Penalty/Boost
    readiness_gap = paper_tier - student_tier
    if readiness_gap >= 2:
        skill_score *= 0.30
    elif readiness_gap == 1:
        skill_score *= 0.65
    elif student_tier <= 2 and paper_genre in (
        "survey_tutorial",
        "applied_tool",
        "benchmark_dataset",
    ):
        skill_score = min(1.0, skill_score + 0.15)

    return max(0.05, min(1.0, skill_score)), gaps, heavy_compute


def _score_interest(paper: CanonicalPaper, queries: list[SearchQuery], me: MeResponse) -> float:
    target_tokens: set[str] = set()
    for q in queries:
        target_tokens |= _tokenize(q.query_text)
    for interest in me.interests:
        target_tokens |= _tokenize(interest.topic)

    if not target_tokens:
        return 0.5

    title_tokens = _tokenize(paper.title)
    abstract_tokens = _tokenize(paper.abstract or "")
    paper_tokens = title_tokens | abstract_tokens

    if not paper_tokens:
        return 0.1

    title_overlap = len(target_tokens & title_tokens) / max(1, min(len(target_tokens), 6))
    overall_overlap = len(target_tokens & paper_tokens) / max(1, min(len(target_tokens), 10))
    return max(0.0, min(1.0, 0.55 * title_overlap + 0.45 * overall_overlap))


def _score_freshness(paper: CanonicalPaper, date_window: DateWindow) -> float:
    eff = _effective_paper_date(paper)
    if eff is None:
        return 0.35
    total_days = max(1, (date_window.to_date - date_window.from_date).days)
    age_days = max(0, (date_window.to_date - eff).days)
    return max(0.0, min(1.0, 1.0 - (age_days / total_days) * 0.75))


def _score_evidence(paper: CanonicalPaper) -> float:
    score = 0.25
    if paper.abstract:
        score += 0.25
    if paper.doi or paper.arxiv_id:
        score += 0.20
    if len(paper.metadata_sources) >= 2:
        score += 0.15
    if paper.open_access_status == "open_access":
        score += 0.15
    return min(1.0, score)


def _score_preference(
    paper: CanonicalPaper,
    me: MeResponse,
    heavy_compute: bool,
    student_tier: int,
    paper_genre: PaperGenre,
) -> float:
    score = 0.70
    if me.preferences:
        if me.preferences.budget_preference == "free_only" and heavy_compute:
            score -= 0.30
        if (
            "research_reproduction" in me.preferences.project_types
            and paper.open_access_status == "open_access"
        ):
            score += 0.15
        if "prototype" in me.preferences.project_types and paper.abstract:
            score += 0.10
    if student_tier <= 2 and paper_genre == "theory_proof":
        score -= 0.25
    return max(0.0, min(1.0, score))


def _classify_difficulty_and_fit(
    total: float,
    skill_score: float,
    gaps: list[SkillGapItem],
    heavy_compute: bool,
    *,
    student_tier: int,
    paper_tier: int,
) -> tuple[DifficultyEstimate, FitLabel]:
    readiness_gap = paper_tier - student_tier
    high_gaps = sum(1 for g in gaps if g.gap == "high")
    med_gaps = sum(1 for g in gaps if g.gap == "medium")

    # Hard Realism Guard: never label a 2+ tier gap paper as accessible or strong_fit
    if readiness_gap >= 2 or high_gaps > 0 or heavy_compute:
        difficulty: DifficultyEstimate = "stretch"
    elif readiness_gap == 1 or med_gaps >= 2:
        difficulty = "advanced" if paper_tier >= 3 else "intermediate"
    elif med_gaps == 1:
        difficulty = "intermediate"
    else:
        difficulty = "accessible"

    if readiness_gap >= 2:
        fit_label: FitLabel = "stretch"
    elif total >= 0.70 and skill_score >= 0.60 and not heavy_compute and readiness_gap <= 0:
        fit_label = "strong_fit"
    elif total >= 0.48 and readiness_gap <= 1:
        fit_label = "good_fit"
    else:
        fit_label = "stretch"

    return difficulty, fit_label


def _build_reasons_and_caveat(
    paper: CanonicalPaper,
    breakdown: ScoreBreakdown,
    buildability: BuildabilitySignals,
    gaps: list[SkillGapItem],
    *,
    student_tier: int,
    paper_tier: int,
    paper_genre: PaperGenre,
) -> tuple[list[str], str]:
    reasons: list[str] = []
    if breakdown.interest_relevance >= 0.5:
        reasons.append("Strong topic alignment with your stated research interests.")
    else:
        reasons.append("Covers concepts adjacent to your selected computing interests.")

    if paper_genre == "survey_tutorial":
        reasons.append(
            "Survey/tutorial format introduces research vocabulary before deep implementation."
        )
    elif paper_genre == "applied_tool":
        reasons.append("Applied tool/system orientation suitable for building an MVP prototype.")
    elif paper_genre == "benchmark_dataset":
        reasons.append("Benchmark/dataset focus gives concrete evaluation targets.")

    if paper_tier <= student_tier and breakdown.skill_fit >= 0.65:
        reasons.append("Prerequisites align well with your current academic stage and skills.")
    elif gaps:
        reasons.append(f"Key prerequisite to study first: {gaps[0].skill}.")

    if buildability.code == "found":
        reasons.append("Abstract or metadata indicates a linked code/repository resource.")
    elif buildability.open_access == "found":
        reasons.append("Open-access text link is available for inspection.")

    readiness_gap = paper_tier - student_tier
    if readiness_gap >= 2:
        caveat = (
            "Estimated 3+ years of domain prerequisites beyond your current profile; "
            "treat this as stretch reading or start with an introductory survey/toolkit first."
        )
    elif not paper.abstract:
        caveat = (
            "Abstract is unavailable in provider metadata; inspect the source landing page "
            "before selecting."
        )
    elif buildability.compute == "partial":
        caveat = (
            "Mentions large-scale compute; scope down to a smaller prototype if on CPU/free tier."
        )
    elif paper.is_preprint is True:
        caveat = (
            "Preprint record; check whether a peer-reviewed version exists and verify setup "
            "details."
        )
    else:
        caveat = "Verify dataset availability and experimental setup in the full source paper."

    return reasons, caveat


def rank_and_select_papers(
    papers: list[CanonicalPaper],
    *,
    me: MeResponse,
    req: RecommendationRunRequest,
    queries: list[SearchQuery],
    date_window: DateWindow,
) -> list[RecommendedPaperOut]:
    """Filter, score with readiness guardrails, diversify, and return up to 6 papers."""
    include_preprints = me.preferences.include_preprints if me.preferences else True
    student_tier = compute_student_readiness_tier(me)
    min_quality_threshold = 0.25

    candidates: list[RecommendedPaperOut] = []
    for paper in papers:
        if not passes_hard_filters(
            paper,
            date_window=date_window,
            include_preprints=include_preprints,
            must_have_open_access_full_text=req.must_have_open_access_full_text,
        ):
            continue

        interest_s = _score_interest(paper, queries, me)
        if interest_s <= 0.0:
            continue

        paper_tier, paper_genre, matched_gates, vocab = _assess_paper_complexity(paper)
        skill_s, gaps, heavy_compute = _evaluate_skills_and_readiness(
            paper,
            me,
            student_tier=student_tier,
            paper_tier=paper_tier,
            paper_genre=paper_genre,
            matched_gates=matched_gates,
        )
        build_signals, build_s = _detect_buildability(paper)
        pref_s = _score_preference(paper, me, heavy_compute, student_tier, paper_genre)
        fresh_s = _score_freshness(paper, date_window)
        ev_s = _score_evidence(paper)

        total = round(
            WEIGHT_INTEREST * interest_s
            + WEIGHT_SKILL * skill_s
            + WEIGHT_BUILDABILITY * build_s
            + WEIGHT_PREFERENCE * pref_s
            + WEIGHT_FRESHNESS * fresh_s
            + WEIGHT_EVIDENCE * ev_s,
            4,
        )

        if total < min_quality_threshold:
            continue

        breakdown = ScoreBreakdown(
            interest_relevance=round(interest_s, 3),
            skill_fit=round(skill_s, 3),
            buildability=round(build_s, 3),
            preference_fit=round(pref_s, 3),
            freshness=round(fresh_s, 3),
            evidence_quality=round(ev_s, 3),
            total=total,
        )
        difficulty, fit_label = _classify_difficulty_and_fit(
            total,
            skill_s,
            gaps,
            heavy_compute,
            student_tier=student_tier,
            paper_tier=paper_tier,
        )
        reasons, caveat = _build_reasons_and_caveat(
            paper,
            breakdown,
            build_signals,
            gaps,
            student_tier=student_tier,
            paper_tier=paper_tier,
            paper_genre=paper_genre,
        )

        candidates.append(
            RecommendedPaperOut(
                rank_position=0,
                paper=paper,
                score_breakdown=breakdown,
                fit_label=fit_label,
                difficulty_estimate=difficulty,
                student_readiness_tier=student_tier,
                paper_complexity_tier=paper_tier,
                paper_genre=paper_genre,
                vocabulary_primer=vocab,
                why_recommended=reasons,
                skill_gaps=gaps,
                buildability=build_signals,
                important_caveat=caveat,
            )
        )

    candidates.sort(key=lambda item: item.score_breakdown.total, reverse=True)

    # Diversity pass: avoid concentrating on identical title prefixes or same first author
    selected: list[RecommendedPaperOut] = []
    seen_author_counts: dict[str, int] = {}
    seen_title_stems: set[str] = set()
    stretch_count = 0
    limit = min(req.max_results, 6)

    for item in candidates:
        if len(selected) >= limit:
            break
        stem = " ".join(item.paper.normalized_title.split()[:4])
        if stem and stem in seen_title_stems:
            continue
        first_author = item.paper.authors[0].lower() if item.paper.authors else ""
        if first_author and seen_author_counts.get(first_author, 0) >= 2:
            continue
        if item.fit_label == "stretch" and stretch_count >= 2 and len(candidates) > limit:
            continue

        if stem:
            seen_title_stems.add(stem)
        if first_author:
            seen_author_counts[first_author] = seen_author_counts.get(first_author, 0) + 1
        if item.fit_label == "stretch":
            stretch_count += 1
        selected.append(item)

    final_results: list[RecommendedPaperOut] = []
    for idx, item in enumerate(selected, start=1):
        final_results.append(item.model_copy(update={"rank_position": idx}))

    return final_results
