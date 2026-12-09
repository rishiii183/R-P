"""Evidence-grounded paper analysis and unsupported-claim audit gate."""

from __future__ import annotations

import re
from datetime import UTC, datetime
from typing import Literal, Protocol
from uuid import uuid4

from pydantic import BaseModel

from app.paper_analysis.ingestion import IngestedPaperContent
from app.paper_analysis.schemas import (
    ClaimWithEvidence,
    EvidenceReference,
    ExperimentsAnalysis,
    LimitationsAnalysis,
    MethodologyAnalysis,
    PaperAnalysisResult,
    PaperIdentityAnalysis,
    ResearchProblemAnalysis,
    SupportLevel,
)
from app.providers.models import CanonicalPaper

INJECTION_PATTERN_RE = re.compile(
    r"(?:ignore (?:all |previous )?instructions|system:|<\|im_start\|>|<\|endoftext\|>)",
    re.IGNORECASE,
)

SENTENCE_SPLIT_RE = re.compile(r"(?<=[.!?])\s+")


class LLMClient(Protocol):
    """Provider-agnostic structured LLM interface."""

    provider_name: str
    model_name: str

    async def generate_structured(
        self,
        *,
        system: str,
        user: str,
        schema: type[BaseModel],
    ) -> BaseModel: ...


def sanitize_untrusted_text(text: str) -> str:
    """Neutralize common prompt-injection control sequences in untrusted paper text."""
    return INJECTION_PATTERN_RE.sub("[redacted-instruction-pattern]", text)


def _publication_status(paper: CanonicalPaper) -> Literal["peer_reviewed", "preprint", "unknown"]:
    if paper.is_preprint is True:
        return "preprint"
    if paper.is_preprint is False and paper.venue:
        return "peer_reviewed"
    return "unknown"


def _find_matching_sentences(
    chunks: list[tuple[str, str, int | None, str]],
    keywords: tuple[str, ...],
    *,
    limit: int = 2,
) -> list[tuple[str, str, int | None, str]]:
    """Return (chunk_id, section, page, sentence) matching any keyword."""
    matches: list[tuple[str, str, int | None, str]] = []
    for chunk_id, section, page, text in chunks:
        for sent in SENTENCE_SPLIT_RE.split(text):
            cleaned = sent.strip()
            if len(cleaned) < 20:
                continue
            low = cleaned.lower()
            if any(kw in low for kw in keywords):
                matches.append((chunk_id, section, page, cleaned[:360]))
                if len(matches) >= limit:
                    return matches
    return matches


def audit_analysis_evidence(analysis: PaperAnalysisResult) -> list[str]:
    """Verify every referenced evidence_id exists in evidence_map and has non-empty excerpt."""
    valid_ids = {ev.evidence_id for ev in analysis.evidence_map if ev.excerpt.strip()}
    issues: list[str] = [
        f"Research problem references missing evidence_id '{ref}'."
        for ref in analysis.research_problem.evidence_refs
        if ref not in valid_ids
    ]

    for idx, contrib in enumerate(analysis.contributions):
        if not contrib.evidence_refs:
            issues.append(f"Contribution #{idx + 1} has no evidence references.")
        issues.extend(
            f"Contribution #{idx + 1} references missing evidence_id '{ref}'."
            for ref in contrib.evidence_refs
            if ref not in valid_ids
        )

    issues.extend(
        f"Methodology references missing evidence_id '{ref}'."
        for ref in analysis.methodology.evidence_refs
        if ref not in valid_ids
    )

    return issues


def analyze_paper_deterministically(
    paper: CanonicalPaper,
    ingested: IngestedPaperContent,
) -> PaperAnalysisResult:
    """Extract an evidence-grounded analysis deterministically from ingested chunks."""
    safe_chunks = [
        (ch.chunk_id, ch.section, ch.page, sanitize_untrusted_text(ch.text))
        for ch in ingested.chunks
    ]

    evidence_map: list[EvidenceReference] = []
    ev_counter = 0

    def add_evidence(
        *,
        claim: str,
        claim_type: Literal["paper_fact", "metadata_fact", "platform_inference"],
        chunk_id: str,
        section: str,
        page: int | None,
        excerpt: str,
    ) -> str:
        nonlocal ev_counter
        ev_counter += 1
        ev_id = f"ev-{ev_counter}"
        support: SupportLevel = (
            "metadata_only" if ingested.evidence_mode == "abstract_only" else "direct"
        )
        if claim_type == "platform_inference":
            support = "indirect"
        evidence_map.append(
            EvidenceReference(
                evidence_id=ev_id,
                claim=claim,
                claim_type=claim_type,
                source_id=chunk_id,
                section=section,
                page=page,
                support_level=support,
                excerpt=excerpt[:400],
            )
        )
        return ev_id

    # 1. Research problem
    prob_matches = _find_matching_sentences(
        safe_chunks,
        ("problem", "challenge", "address", "study", "investigate", "vulnerable", "attack"),
        limit=1,
    )
    if prob_matches:
        cid, sec, pg, sent = prob_matches[0]
        prob_ev = add_evidence(
            claim=sent,
            claim_type="paper_fact" if ingested.evidence_mode == "full_text" else "metadata_fact",
            chunk_id=cid,
            section=sec,
            page=pg,
            excerpt=sent,
        )
        research_problem = ResearchProblemAnalysis(summary=sent, evidence_refs=[prob_ev])
    else:
        fallback_cid, fallback_sec, fallback_pg, fallback_txt = safe_chunks[0]
        prob_ev = add_evidence(
            claim=f"Topic derived from title/abstract: {paper.title}",
            claim_type="metadata_fact",
            chunk_id=fallback_cid,
            section=fallback_sec,
            page=fallback_pg,
            excerpt=fallback_txt[:300],
        )
        research_problem = ResearchProblemAnalysis(
            summary=f"Addresses topics around: {paper.title}.",
            evidence_refs=[prob_ev],
        )

    # 2. Contributions
    contrib_matches = _find_matching_sentences(
        safe_chunks,
        ("propose", "present", "introduce", "demonstrate", "contribute", "novel", "show that"),
        limit=2,
    )
    contributions: list[ClaimWithEvidence] = []
    for cid, sec, pg, sent in contrib_matches:
        ev_id = add_evidence(
            claim=sent,
            claim_type="paper_fact" if ingested.evidence_mode == "full_text" else "metadata_fact",
            chunk_id=cid,
            section=sec,
            page=pg,
            excerpt=sent,
        )
        contributions.append(ClaimWithEvidence(claim=sent, evidence_refs=[ev_id]))

    # 3. Methodology
    method_matches = _find_matching_sentences(
        safe_chunks,
        ("method", "pipeline", "architecture", "algorithm", "approach", "framework", "stage"),
        limit=2,
    )
    if method_matches:
        method_refs: list[str] = []
        components: list[str] = []
        for cid, sec, pg, sent in method_matches:
            ev_id = add_evidence(
                claim=sent,
                claim_type=(
                    "paper_fact" if ingested.evidence_mode == "full_text" else "metadata_fact"
                ),
                chunk_id=cid,
                section=sec,
                page=pg,
                excerpt=sent,
            )
            method_refs.append(ev_id)
            components.append(sent)
        methodology = MethodologyAnalysis(
            overview=method_matches[0][3],
            components=components,
            evidence_refs=method_refs,
        )
    else:
        methodology = MethodologyAnalysis(
            overview="Detailed methodology steps were not found in the accessible text.",
            components=[],
            evidence_refs=[],
        )

    # 4. Experiments & missing information
    full_text_lower = " ".join(txt.lower() for _, _, _, txt in safe_chunks)
    missing_info: list[str] = []

    datasets = [
        ds_sent[3]
        for ds_sent in _find_matching_sentences(
            safe_chunks, ("dataset", "benchmark", "corpus"), limit=2
        )
    ]
    if not datasets:
        missing_info.append("Dataset details: not_found_in_accessible_text")

    metrics = [
        m_sent[3]
        for m_sent in _find_matching_sentences(
            safe_chunks,
            ("accuracy", "f1", "precision", "recall", "auc", "latency", "score"),
            limit=2,
        )
    ]
    if not metrics:
        missing_info.append("Evaluation metrics: not_found_in_accessible_text")

    compute_known: Literal["known", "unknown"] = "unknown"
    compute_details: str | None = None
    compute_matches = _find_matching_sentences(
        safe_chunks, ("gpu", "a100", "h100", "v100", "cpu", "vram", "memory"), limit=1
    )
    if compute_matches:
        compute_known = "known"
        compute_details = compute_matches[0][3]
    else:
        missing_info.append("Compute / hardware requirements: unknown")

    if not paper.oa_pdf_url:
        missing_info.append("Open-access PDF link: not_found_in_accessible_text")

    # 5. Limitations & prerequisites
    author_lims = [
        m[3]
        for m in _find_matching_sentences(
            safe_chunks, ("limitation", "future work", "drawback", "threat to validity"), limit=2
        )
    ]
    inferred_lims = [
        ingested.limitation_notice,
    ]
    if compute_known == "unknown":
        inferred_lims.append(
            "Hardware requirements are not stated in accessible text; validate resource needs "
            "before starting implementation."
        )

    prerequisites: list[str] = []
    if any(k in full_text_lower for k in ("python", "pytorch", "tensorflow", "llm", "transformer")):
        prerequisites.append("Python programming and ML/LLM framework basics")
    if any(k in full_text_lower for k in ("injection", "security", "adversarial", "vulnerability")):
        prerequisites.append("Application security and threat-testing fundamentals")
    if not prerequisites:
        prerequisites.append("Programming fundamentals in the paper's target domain")

    result = PaperAnalysisResult(
        analysis_id=uuid4(),
        paper_id=paper.canonical_id,
        evidence_mode=ingested.evidence_mode,
        limitation_notice=ingested.limitation_notice,
        source_content_hash=ingested.content_hash,
        analysis_schema_version="1.0",
        model_provider="deterministic",
        model_name="rule-extractor-v1",
        paper_identity=PaperIdentityAnalysis(
            title=paper.title,
            authors=paper.authors,
            doi=paper.doi,
            arxiv_id=paper.arxiv_id,
            publication_status=_publication_status(paper),
        ),
        research_problem=research_problem,
        contributions=contributions,
        methodology=methodology,
        experiments=ExperimentsAnalysis(
            datasets=datasets,
            baselines=[],
            metrics=metrics,
            reported_results=[],
            compute_requirements=compute_known,
            compute_details=compute_details,
        ),
        limitations=LimitationsAnalysis(
            author_stated=author_lims,
            platform_inferred=inferred_lims,
        ),
        prerequisites=prerequisites,
        missing_information=missing_info,
        evidence_map=evidence_map,
        created_at=datetime.now(UTC),
    )

    audit_issues = audit_analysis_evidence(result)
    if audit_issues:
        result.limitations.platform_inferred.extend(audit_issues)

    return result
