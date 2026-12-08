"""Pydantic schemas for project blueprints, tasks, and workspace endpoints."""

from __future__ import annotations

from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, Field

ProjectType = Literal[
    "faithful_reproduction_attempt",
    "core_method_prototype",
    "inspired_application",
    "extension",
]
MappingClassification = Literal[
    "faithful_core",
    "student_adaptation",
    "student_added_feature",
    "suggested_extension",
]
ProjectStatus = Literal["planning", "in_progress", "completed", "archived"]
TaskStatus = Literal["todo", "in_progress", "done", "skipped"]


class ProjectConstraints(BaseModel):
    """Student time, team, and budget constraints for blueprint scoping."""

    duration_weeks: int = Field(default=6, ge=1, le=52)
    hours_per_week: float = Field(default=8.0, gt=0, le=80)
    solo: bool = True
    budget: str = Field(default="free_only", max_length=60)


class CreateProjectFromPaperRequest(BaseModel):
    """POST /v1/projects/from-paper request body."""

    paper_id: UUID
    project_type: ProjectType = "core_method_prototype"
    constraints: ProjectConstraints = Field(default_factory=ProjectConstraints)


class PaperSummaryBlock(BaseModel):
    """Original research summary grounded in evidence refs."""

    problem: str
    method: str
    contribution: str
    evidence_refs: list[str] = Field(default_factory=list)


class ScopeBlock(BaseModel):
    """Explicit scope boundaries separating paper core from adaptations."""

    included: list[str] = Field(default_factory=list)
    excluded: list[str] = Field(default_factory=list)
    adaptations: list[str] = Field(default_factory=list)


class ResearchToBuildMappingRow(BaseModel):
    """Traceability row mapping paper evidence to a prototype component."""

    paper_evidence: str
    student_implementation: str
    classification: MappingClassification


class ArchitectureBlock(BaseModel):
    """System architecture and trust boundaries."""

    components: list[str] = Field(default_factory=list)
    data_flow: list[str] = Field(default_factory=list)
    trust_boundaries: list[str] = Field(default_factory=list)


class ModuleSpec(BaseModel):
    """Single buildable module in the student prototype."""

    name: str
    responsibility: str
    inputs: list[str] = Field(default_factory=list)
    outputs: list[str] = Field(default_factory=list)
    dependencies: list[str] = Field(default_factory=list)


class MilestoneSpec(BaseModel):
    """Sequenced implementation milestone."""

    title: str
    description: str
    deliverable: str
    exit_criteria: str
    estimated_hours: float = Field(gt=0)


class EvaluationPlanBlock(BaseModel):
    """Baselines, test cases, and metrics for student validation."""

    baselines: list[str] = Field(default_factory=list)
    test_cases: list[str] = Field(default_factory=list)
    metrics: list[str] = Field(default_factory=list)


class ProjectBlueprint(BaseModel):
    """Complete evidence-grounded student project blueprint."""

    title: str
    project_type: ProjectType
    overview: str
    paper_summary: PaperSummaryBlock
    scope: ScopeBlock
    research_to_build_mapping: list[ResearchToBuildMappingRow] = Field(default_factory=list)
    architecture: ArchitectureBlock
    stack: list[str] = Field(default_factory=list)
    modules: list[ModuleSpec] = Field(default_factory=list)
    milestones: list[MilestoneSpec] = Field(default_factory=list)
    datasets_and_resources: list[str] = Field(default_factory=list)
    evaluation_plan: EvaluationPlanBlock
    skill_roadmap: list[str] = Field(default_factory=list)
    risks_and_limitations: list[str] = Field(default_factory=list)
    extensions: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)
    blueprint_schema_version: str = "1.0"
    model_provider: str = "deterministic"
    model_name: str = "blueprint-planner-v1"


class ProjectTaskOut(BaseModel):
    """Trackable task generated from blueprint milestones."""

    id: UUID
    project_id: UUID
    title: str
    description: str | None = None
    sequence_order: int
    status: TaskStatus = "todo"
    estimated_hours: float | None = None
    updated_at: datetime


class ProjectOut(BaseModel):
    """Full project workspace response."""

    id: UUID
    user_id: UUID
    paper_id: UUID
    paper_analysis_id: UUID | None = None
    title: str
    project_type: ProjectType
    status: ProjectStatus = "planning"
    blueprint: ProjectBlueprint
    tasks: list[ProjectTaskOut] = Field(default_factory=list)
    created_at: datetime
    updated_at: datetime


class ProjectSummaryOut(BaseModel):
    """Compact project summary for /v1/projects list and dashboard."""

    id: UUID
    paper_id: UUID
    title: str
    project_type: ProjectType
    status: ProjectStatus
    task_count: int = 0
    done_count: int = 0
    updated_at: datetime


class ProjectUpdateRequest(BaseModel):
    """PATCH /v1/projects/{project_id} request body."""

    title: str | None = Field(default=None, min_length=1, max_length=200)
    status: ProjectStatus | None = None


class ProjectTaskUpdateRequest(BaseModel):
    """PATCH /v1/projects/{project_id}/tasks/{task_id} request body."""

    status: TaskStatus
    description: str | None = Field(default=None, max_length=1000)
