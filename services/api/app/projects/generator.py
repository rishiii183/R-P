"""Evidence-grounded project blueprint generator and quality audit gate."""

from __future__ import annotations

import json
import logging

from app.api.v1.schemas import MeResponse
from app.core.llm import LLMClient, LLMError
from app.paper_analysis.analyzer import sanitize_untrusted_text
from app.paper_analysis.schemas import PaperAnalysisResult
from app.projects.schemas import (
    ArchitectureBlock,
    CreateProjectFromPaperRequest,
    EvaluationPlanBlock,
    MilestoneSpec,
    ModuleSpec,
    PaperSummaryBlock,
    ProjectBlueprint,
    ResearchToBuildMappingRow,
    ScopeBlock,
)
from app.providers.models import CanonicalPaper

logger = logging.getLogger(__name__)

BLUEPRINT_SYSTEM_PROMPT = """You are a technical project planner. Create a student-specific
implementation blueprint from the supplied paper analysis and student profile.
Do not pretend the proposed student project is the exact original paper implementation.
Use only supplied source evidence for claims about the original paper. Any new architecture,
UI, simplification, or additional experiment must be labelled as a student adaptation or
suggested extension. Do not invent dataset, code, DOI, venue, metric, or result URLs.
Return strictly valid JSON matching the requested ProjectBlueprint schema."""


def audit_blueprint_quality(
    blueprint: ProjectBlueprint,
    *,
    analysis: PaperAnalysisResult,
    request: CreateProjectFromPaperRequest,
) -> list[str]:
    """Verify evidence references, time-budget alignment, and required sections."""
    issues: list[str] = []
    valid_ev_ids = {ev.evidence_id for ev in analysis.evidence_map}

    if analysis.evidence_map and not blueprint.paper_summary.evidence_refs:
        issues.append("paper_summary.evidence_refs must reference at least one evidence_id.")
    issues.extend(
        f"paper_summary references unknown evidence_id '{ref}'."
        for ref in blueprint.paper_summary.evidence_refs
        if ref not in valid_ev_ids
    )

    if not blueprint.modules:
        issues.append("Blueprint must define at least one implementation module.")
    if not blueprint.milestones:
        issues.append("Blueprint must define at least one milestone.")

    total_budget_hours = request.constraints.duration_weeks * request.constraints.hours_per_week
    planned_hours = sum(m.estimated_hours for m in blueprint.milestones)
    if planned_hours > total_budget_hours * 1.15:
        issues.append(
            f"Planned hours ({planned_hours:.1f}h) exceed student budget "
            f"({total_budget_hours:.1f}h)."
        )

    return issues


def _select_stack(me: MeResponse, request: CreateProjectFromPaperRequest) -> list[str]:
    skill_names = [s.name for s in me.skills]
    stack: list[str] = []
    if any("python" in s.lower() for s in skill_names) or not skill_names:
        stack.append("Python 3.12+ (student skill match / core prototype)")
    if any("typescript" in s.lower() or "next" in s.lower() for s in skill_names):
        stack.append("Next.js + TypeScript (optional minimal UI)")
    if any("pytorch" in s.lower() for s in skill_names):
        stack.append("PyTorch (CPU or small-sample mode)")
    stack.append("pytest (reproducible evaluation & unit tests)")
    if request.constraints.budget == "free_only":
        stack.append("Local CPU / free-tier datasets (free_only constraint)")
    return stack


def generate_blueprint_deterministically(
    *,
    paper: CanonicalPaper,
    analysis: PaperAnalysisResult,
    me: MeResponse,
    request: CreateProjectFromPaperRequest,
) -> ProjectBlueprint:
    """Build a scoped, evidence-grounded blueprint without external LLM calls."""
    total_hours = max(
        4.0,
        round(request.constraints.duration_weeks * request.constraints.hours_per_week, 1),
    )
    effective_type = request.project_type
    assumptions: list[str] = []

    if (
        effective_type == "faithful_reproduction_attempt"
        and analysis.evidence_mode == "abstract_only"
    ):
        effective_type = "core_method_prototype"
        assumptions.append(
            "Downgraded from faithful reproduction to core_method_prototype because only the "
            "abstract/metadata was accessible."
        )

    if analysis.experiments.compute_requirements == "unknown":
        assumptions.append(
            "Paper compute requirements were unknown in accessible text; prototype assumes a "
            "small-scale CPU/free-tier sample."
        )

    short_title = paper.title[:70].rstrip()
    title = f"Prototype: {short_title}"
    contrib_text = (
        analysis.contributions[0].claim
        if analysis.contributions
        else "No explicit contribution sentence extracted from accessible text."
    )
    evidence_refs = list(
        dict.fromkeys(analysis.research_problem.evidence_refs + analysis.methodology.evidence_refs)
    )
    if not evidence_refs and analysis.evidence_map:
        evidence_refs = [analysis.evidence_map[0].evidence_id]

    mapping: list[ResearchToBuildMappingRow] = [
        ResearchToBuildMappingRow(
            paper_evidence=analysis.methodology.overview,
            student_implementation=(
                "Implement a minimal, testable Python pipeline capturing the core workflow."
            ),
            classification=(
                "faithful_core" if analysis.evidence_mode == "full_text" else "student_adaptation"
            ),
        ),
        ResearchToBuildMappingRow(
            paper_evidence=(
                analysis.experiments.datasets[0]
                if analysis.experiments.datasets
                else "Dataset details not found in accessible text"
            ),
            student_implementation=(
                "Use a small public sample or synthetic test cases sized for student hardware."
            ),
            classification="student_adaptation",
        ),
        ResearchToBuildMappingRow(
            paper_evidence="Paper does not specify a student developer CLI or web demo",
            student_implementation="Add a CLI runner and structured test report.",
            classification="student_added_feature",
        ),
    ]

    datasets_and_resources: list[str] = []
    if paper.landing_page_url:
        datasets_and_resources.append(f"Source paper page: {paper.landing_page_url}")
    if paper.oa_pdf_url:
        datasets_and_resources.append(f"Open-access PDF: {paper.oa_pdf_url}")
    if analysis.experiments.datasets:
        datasets_and_resources.extend(analysis.experiments.datasets)
    else:
        datasets_and_resources.append(
            "Dataset link not found in accessible text — inspect original paper before starting."
        )

    # Distribute total_hours cleanly across 4 milestones
    weights = [0.20, 0.35, 0.25, 0.20]
    milestones = [
        MilestoneSpec(
            title="01. Environment, Data Sample & Reading Notes",
            description=(
                "Set up repository, review prerequisite vocabulary, and assemble a small "
                "public/synthetic input sample."
            ),
            deliverable="Reproducible project skeleton + sample test fixture",
            exit_criteria="Sample fixture loads and passes schema checks.",
            estimated_hours=round(total_hours * weights[0], 1),
        ),
        MilestoneSpec(
            title="02. Core Method Module",
            description="Implement the central processing stage adapted from the paper.",
            deliverable="Working core pipeline module with unit tests",
            exit_criteria="Core module produces deterministic output on sample inputs.",
            estimated_hours=round(total_hours * weights[1], 1),
        ),
        MilestoneSpec(
            title="03. Baseline & Evaluation Runner",
            description="Compare the prototype against a simple baseline using explicit metrics.",
            deliverable="Evaluation script and logged metrics summary",
            exit_criteria="Baseline vs. prototype metrics recorded reproducibly.",
            estimated_hours=round(total_hours * weights[2], 1),
        ),
        MilestoneSpec(
            title="04. Documentation & Student Extension",
            description="Document paper deviations, limitations, and one small original extension.",
            deliverable="README with paper-vs-prototype comparison + demo CLI/UI",
            exit_criteria="All tests pass and limitations are clearly documented.",
            estimated_hours=round(total_hours * weights[3], 1),
        ),
    ]

    return ProjectBlueprint(
        title=title,
        project_type=effective_type,
        overview=(
            f"A {request.constraints.duration_weeks}-week "
            f"({'solo' if request.constraints.solo else 'team'}) prototype inspired by "
            f"'{paper.title}', scoped to {total_hours:.0f} total hours and "
            f"'{request.constraints.budget}' resources."
        ),
        paper_summary=PaperSummaryBlock(
            problem=analysis.research_problem.summary,
            method=analysis.methodology.overview,
            contribution=contrib_text,
            evidence_refs=evidence_refs,
        ),
        scope=ScopeBlock(
            included=[
                "Core method pipeline scaled to a small, verifiable dataset",
                "Automated baseline comparison and unit test suite",
                "Clear README separating paper claims from student adaptations",
            ],
            excluded=[
                "Large-scale multi-GPU pretraining or proprietary dataset reproduction",
                "Unverified claims not established in the accessible paper text",
            ],
            adaptations=[
                "Simplified data loader using a small public/synthetic sample",
                "Added local CLI / JSON report output for reproducible testing",
            ],
        ),
        research_to_build_mapping=mapping,
        architecture=ArchitectureBlock(
            components=[
                "Input Loader (validated schema, untrusted-input safe)",
                "Core Method Engine (adapted from paper)",
                "Evaluation Harness (baseline + metric logger)",
                "CLI / Report Interface (student addition)",
            ],
            data_flow=[
                (
                    "Sample input -> Input Loader -> Core Method Engine -> "
                    "Evaluation Harness -> Report"
                ),
            ],
            trust_boundaries=[
                (
                    "Treat external datasets/documents as untrusted input; "
                    "never auto-execute downloaded code."
                ),
            ],
        ),
        stack=_select_stack(me, request),
        modules=[
            ModuleSpec(
                name="loader",
                responsibility="Validate and load small public or synthetic evaluation samples.",
                inputs=["file path or fixture name"],
                outputs=["validated sample records"],
                dependencies=[],
            ),
            ModuleSpec(
                name="core_method",
                responsibility="Execute the adapted core algorithm/pipeline from the paper.",
                inputs=["validated sample records"],
                outputs=["predictions or structured outputs"],
                dependencies=["loader"],
            ),
            ModuleSpec(
                name="evaluator",
                responsibility="Compare core_method against a simple baseline.",
                inputs=["predictions", "ground truth labels"],
                outputs=["metric summary JSON"],
                dependencies=["core_method"],
            ),
        ],
        milestones=milestones,
        datasets_and_resources=datasets_and_resources,
        evaluation_plan=EvaluationPlanBlock(
            baselines=["Simple rule-based or zero-shot baseline for sanity comparison"],
            test_cases=[
                "Happy-path fixture verification",
                "Edge-case / malformed input handling",
                "Baseline vs. prototype metric comparison",
            ],
            metrics=analysis.experiments.metrics
            or ["Task accuracy / pass rate (define on sample)"],
        ),
        skill_roadmap=analysis.prerequisites,
        risks_and_limitations=[
            *analysis.limitations.author_stated,
            *analysis.limitations.platform_inferred,
        ],
        extensions=[
            "SUGGESTED EXTENSION: Add cross-domain failure test cases beyond the paper.",
            "SUGGESTED EXTENSION: Build a lightweight Neo-Brutalist web demo wrapper.",
        ],
        assumptions=assumptions,
    )


async def generate_project_blueprint(
    *,
    paper: CanonicalPaper,
    analysis: PaperAnalysisResult,
    me: MeResponse,
    request: CreateProjectFromPaperRequest,
    llm_client: LLMClient | None = None,
) -> ProjectBlueprint:
    """Generate a blueprint via Gemini LLMClient when configured, else deterministic planner."""
    if llm_client is not None:
        user_payload = {
            "student_profile": {
                "academic_year": me.profile.academic_year if me.profile else None,
                "domain_knowledge_level": (
                    me.profile.domain_knowledge_level if me.profile else None
                ),
                "skills": [s.model_dump() for s in me.skills],
            },
            "constraints": request.constraints.model_dump(),
            "requested_project_type": request.project_type,
            "paper_analysis": json.loads(sanitize_untrusted_text(analysis.model_dump_json())),
        }
        try:
            candidate = await llm_client.generate_structured(
                system=BLUEPRINT_SYSTEM_PROMPT,
                user=json.dumps(user_payload),
                schema=ProjectBlueprint,
            )
            candidate = candidate.model_copy(
                update={
                    "model_provider": llm_client.provider_name,
                    "model_name": llm_client.model_name,
                }
            )
            issues = audit_blueprint_quality(candidate, analysis=analysis, request=request)
            if not issues:
                return candidate
            logger.warning("LLM blueprint failed quality gate (%s); using fallback.", issues)
        except LLMError as exc:
            logger.warning("LLM blueprint generation failed (%s); using fallback.", exc)

    return generate_blueprint_deterministically(
        paper=paper,
        analysis=analysis,
        me=me,
        request=request,
    )
