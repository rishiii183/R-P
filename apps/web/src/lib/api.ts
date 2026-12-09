import type {
  ApiErrorResponse,
  DifficultyEstimate,
  FitLabel,
  JobStatus,
} from "@repro/shared";
import { getSupabaseBrowserClient } from "./supabase";

export type { DifficultyEstimate, FitLabel };
export type RunStatus = JobStatus;

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export type DomainKnowledgeLevel =
  | "beginner"
  | "familiar"
  | "intermediate"
  | "advanced";

export type SkillCategory =
  | "language"
  | "framework"
  | "tool"
  | "concept"
  | "hardware";

export type SkillProficiency =
  | "learning"
  | "basic"
  | "comfortable"
  | "advanced";

export type TeamPreference = "solo" | "team" | "either";
export type BudgetPreference =
  | "free_only"
  | "low_cost"
  | "cloud_credits"
  | "flexible";

export interface ProfileData {
  display_name: string | null;
  degree_name: string;
  branch_name: string;
  institution_name: string | null;
  academic_year: number;
  domain_knowledge_level: DomainKnowledgeLevel;
  profile_notes: string | null;
}

export interface SkillItem {
  name: string;
  category: SkillCategory;
  proficiency: SkillProficiency;
}

export interface InterestItem {
  domain: string;
  topic: string;
  priority: number;
}

export interface PreferencesData {
  publication_window_years: number;
  project_types: string[];
  hours_per_week: number | null;
  duration_weeks: number | null;
  team_preference: TeamPreference;
  budget_preference: BudgetPreference;
  hardware_constraints: {
    gpu_available: boolean;
    cloud_available: boolean;
    notes: string | null;
  };
  include_preprints: boolean;
}

export interface MeResponse {
  user_id: string;
  email: string | null;
  profile: (ProfileData & { user_id: string }) | null;
  skills: SkillItem[];
  interests: InterestItem[];
  preferences: PreferencesData | null;
  onboarding_complete: boolean;
}

export class ApiClientError extends Error {
  code: string;
  retryable: boolean;
  status: number;

  constructor(message: string, code: string, retryable: boolean, status: number) {
    super(message);
    this.code = code;
    this.retryable = retryable;
    this.status = status;
  }
}

async function getAccessToken(): Promise<string | null> {
  const client = getSupabaseBrowserClient();
  if (!client) return null;
  const { data } = await client.auth.getSession();
  return data.session?.access_token ?? null;
}

async function apiRequest<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = await getAccessToken();
  if (!token) {
    throw new ApiClientError(
      "You must be signed in to perform this action.",
      "UNAUTHORIZED",
      false,
      401,
    );
  }

  const headers = new Headers(init.headers);
  headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE_URL}${path}`, {
    ...init,
    headers,
  });

  if (res.status === 204) {
    return undefined as T;
  }

  if (!res.ok) {
    let parsed: ApiErrorResponse | null = null;
    try {
      parsed = (await res.json()) as ApiErrorResponse;
    } catch {
      parsed = null;
    }
    if (parsed?.error) {
      throw new ApiClientError(
        parsed.error.message,
        parsed.error.code,
        parsed.error.retryable,
        res.status,
      );
    }
    throw new ApiClientError(
      "Request failed. Please try again.",
      "REQUEST_FAILED",
      res.status >= 500,
      res.status,
    );
  }

  return (await res.json()) as T;
}

export const meApi = {
  getMe: () => apiRequest<MeResponse>("/v1/me"),
  updateProfile: (data: ProfileData) =>
    apiRequest<ProfileData & { user_id: string }>("/v1/me/profile", {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  updateSkills: (skills: SkillItem[]) =>
    apiRequest<SkillItem[]>("/v1/me/skills", {
      method: "PUT",
      body: JSON.stringify({ skills }),
    }),
  updateInterests: (interests: InterestItem[]) =>
    apiRequest<InterestItem[]>("/v1/me/interests", {
      method: "PUT",
      body: JSON.stringify({ interests }),
    }),
  updatePreferences: (data: PreferencesData) =>
    apiRequest<PreferencesData>("/v1/me/preferences", {
      method: "PUT",
      body: JSON.stringify(data),
    }),
  deleteMe: () => apiRequest<void>("/v1/me", { method: "DELETE" }),
};

export type SignalStatus = "found" | "partial" | "not_found" | "unknown";

export interface SourceProvenance {
  provider: string;
  provider_record_id: string;
  source_url: string | null;
  source_first_submitted_at: string | null;
  source_updated_at: string | null;
  source_publication_date: string | null;
  retrieved_at: string;
}

export interface CanonicalPaper {
  canonical_id: string;
  normalized_title: string;
  title: string;
  abstract: string | null;
  authors: string[];
  doi: string | null;
  arxiv_id: string | null;
  semantic_scholar_id: string | null;
  openalex_id: string | null;
  publisher_publication_date: string | null;
  publication_year: number | null;
  first_submitted_at: string | null;
  repository_updated_at: string | null;
  version_label: string | null;
  venue: string | null;
  publication_type: string | null;
  is_preprint: boolean | null;
  language_code: string | null;
  open_access_status: string;
  landing_page_url: string | null;
  oa_pdf_url: string | null;
  metadata_confidence: string;
  metadata_sources: SourceProvenance[];
  indexed_at: string;
}

export interface RecommendationRunRequest {
  topic_override?: string | null;
  domains?: string[];
  publication_window_years?: number | null;
  must_have_open_access_full_text?: boolean;
  max_results?: number;
}

export interface RecommendationRunCreated {
  run_id: string;
  status: RunStatus;
  status_url: string;
}

export interface RecommendationRunSummary {
  run_id: string;
  status: RunStatus;
  progress_stage: string;
  sources_used: string[];
  sources_unavailable: string[];
  date_window: {
    from_date: string;
    to_date: string;
  };
  recommendation_count: number;
  error_message: string | null;
  created_at: string;
  completed_at: string | null;
}

export interface SkillGapItem {
  skill: string;
  current_level: string;
  gap: "none" | "low" | "medium" | "high";
  reason: string;
  learning_outcome: string | null;
}

export interface BuildabilitySignals {
  method_clarity: SignalStatus;
  dataset: SignalStatus;
  code: SignalStatus;
  compute: SignalStatus;
  open_access: SignalStatus;
}

export interface ScoreBreakdown {
  interest_relevance: number;
  skill_fit: number;
  buildability: number;
  preference_fit: number;
  freshness: number;
  evidence_quality: number;
  total: number;
}

export interface VocabularyTerm {
  term: string;
  plain_explanation: string;
}

export type PaperGenre =
  | "survey_tutorial"
  | "applied_tool"
  | "benchmark_dataset"
  | "theory_proof"
  | "general";

export interface RecommendedPaperOut {
  rank_position: number;
  paper: CanonicalPaper;
  score_breakdown: ScoreBreakdown;
  fit_label: FitLabel;
  difficulty_estimate: DifficultyEstimate;
  student_readiness_tier: number;
  paper_complexity_tier: number;
  paper_genre: PaperGenre;
  vocabulary_primer: VocabularyTerm[];
  why_recommended: string[];
  skill_gaps: SkillGapItem[];
  buildability: BuildabilitySignals;
  important_caveat: string;
}

export interface PaperFeedbackRequest {
  relevance: "relevant" | "not_relevant";
  difficulty_feedback: "too_easy" | "right_level" | "too_difficult";
  would_build: boolean;
  reason?: string | null;
}

export const recommendationApi = {
  createRun: (body: RecommendationRunRequest) =>
    apiRequest<RecommendationRunCreated>("/v1/recommendation-runs", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listRuns: () => apiRequest<RecommendationRunSummary[]>("/v1/recommendation-runs"),
  getRun: (runId: string) =>
    apiRequest<RecommendationRunSummary>(`/v1/recommendation-runs/${runId}`),
  getRunResults: (runId: string) =>
    apiRequest<RecommendedPaperOut[]>(`/v1/recommendation-runs/${runId}/results`),
};

export const papersApi = {
  getPaper: (paperId: string) => apiRequest<CanonicalPaper>(`/v1/papers/${paperId}`),
  submitFeedback: (paperId: string, body: PaperFeedbackRequest) =>
    apiRequest<unknown>(`/v1/papers/${paperId}/feedback`, {
      method: "POST",
      body: JSON.stringify(body),
    }),
};

export const savedPapersApi = {
  listSaved: () => apiRequest<CanonicalPaper[]>("/v1/saved-papers"),
  save: (paperId: string) =>
    apiRequest<void>(`/v1/saved-papers/${paperId}`, { method: "PUT" }),
  unsave: (paperId: string) =>
    apiRequest<void>(`/v1/saved-papers/${paperId}`, { method: "DELETE" }),
};

export interface EvidenceReference {
  evidence_id: string;
  claim: string;
  claim_type: "paper_fact" | "metadata_fact" | "platform_inference";
  source_id: string;
  section: string;
  page: number | null;
  support_level: "direct" | "indirect" | "metadata_only";
  excerpt: string;
}

export interface PaperAnalysisResult {
  analysis_id: string;
  paper_id: string;
  evidence_mode: "full_text" | "abstract_only";
  limitation_notice: string;
  source_content_hash: string;
  analysis_schema_version: string;
  model_provider: string;
  model_name: string;
  paper_identity: {
    title: string;
    authors: string[];
    doi: string | null;
    arxiv_id: string | null;
    publication_status: "peer_reviewed" | "preprint" | "unknown";
  };
  research_problem: {
    summary: string;
    evidence_refs: string[];
  };
  contributions: Array<{
    claim: string;
    evidence_refs: string[];
  }>;
  methodology: {
    overview: string;
    components: string[];
    inputs: string[];
    outputs: string[];
    evidence_refs: string[];
  };
  experiments: {
    datasets: string[];
    baselines: string[];
    metrics: string[];
    reported_results: string[];
    compute_requirements: "known" | "unknown";
    compute_details: string | null;
  };
  limitations: {
    author_stated: string[];
    platform_inferred: string[];
  };
  prerequisites: string[];
  missing_information: string[];
  evidence_map: EvidenceReference[];
  created_at: string;
}

export interface JobCreatedResponse {
  job_id: string;
  status: RunStatus;
  status_url: string;
}

export interface JobStatusResponse {
  job_id: string;
  job_type: string;
  status: RunStatus;
  progress_stage: string;
  attempt: number;
  result_reference: string | null;
  error_message: string | null;
  created_at: string;
  updated_at: string;
}

export const analysisApi = {
  startAnalysis: (
    paperId: string,
    depth: "full_if_available" | "abstract_only" = "full_if_available",
  ) =>
    apiRequest<JobCreatedResponse>(`/v1/papers/${paperId}/analysis`, {
      method: "POST",
      body: JSON.stringify({ analysis_depth: depth, preferred_language: "en" }),
    }),
  getAnalysis: (paperId: string) =>
    apiRequest<PaperAnalysisResult>(`/v1/papers/${paperId}/analysis`),
};

export const jobsApi = {
  getJob: (jobId: string) => apiRequest<JobStatusResponse>(`/v1/jobs/${jobId}`),
  async poll(
    jobId: string,
    onProgress?: (stage: string) => void,
    intervalMs = 450,
  ): Promise<JobStatusResponse> {
    for (;;) {
      const job = await this.getJob(jobId);
      onProgress?.(job.progress_stage);
      if (job.status === "succeeded") {
        return job;
      }
      if (job.status === "failed" || job.status === "cancelled") {
        throw new Error(job.error_message || "Background job failed.");
      }
      await new Promise((resolve) => setTimeout(resolve, intervalMs));
    }
  },
};

export type ProjectType =
  | "faithful_reproduction_attempt"
  | "core_method_prototype"
  | "inspired_application"
  | "extension";
export type ProjectStatus = "planning" | "in_progress" | "completed" | "archived";
export type TaskStatus = "todo" | "in_progress" | "done" | "skipped";

export interface ProjectBlueprint {
  title: string;
  project_type: ProjectType;
  overview: string;
  paper_summary: {
    problem: string;
    method: string;
    contribution: string;
    evidence_refs: string[];
  };
  scope: {
    included: string[];
    excluded: string[];
    adaptations: string[];
  };
  research_to_build_mapping: Array<{
    paper_evidence: string;
    student_implementation: string;
    classification:
      | "faithful_core"
      | "student_adaptation"
      | "student_added_feature"
      | "suggested_extension";
  }>;
  architecture: {
    components: string[];
    data_flow: string[];
    trust_boundaries: string[];
  };
  stack: string[];
  modules: Array<{
    name: string;
    responsibility: string;
    inputs: string[];
    outputs: string[];
    dependencies: string[];
  }>;
  milestones: Array<{
    title: string;
    description: string;
    deliverable: string;
    exit_criteria: string;
    estimated_hours: number;
  }>;
  datasets_and_resources: string[];
  evaluation_plan: {
    baselines: string[];
    test_cases: string[];
    metrics: string[];
  };
  skill_roadmap: string[];
  risks_and_limitations: string[];
  extensions: string[];
  assumptions: string[];
  model_provider: string;
  model_name: string;
}

export interface ProjectTaskOut {
  id: string;
  project_id: string;
  title: string;
  description: string | null;
  sequence_order: number;
  status: TaskStatus;
  estimated_hours: number | null;
  updated_at: string;
}

export interface ProjectOut {
  id: string;
  user_id: string;
  paper_id: string;
  paper_analysis_id: string | null;
  title: string;
  project_type: ProjectType;
  status: ProjectStatus;
  blueprint: ProjectBlueprint;
  tasks: ProjectTaskOut[];
  created_at: string;
  updated_at: string;
}

export interface ProjectSummaryOut {
  id: string;
  paper_id: string;
  title: string;
  project_type: ProjectType;
  status: ProjectStatus;
  task_count: number;
  done_count: number;
  updated_at: string;
}

export const projectsApi = {
  createFromPaper: (body: {
    paper_id: string;
    project_type: ProjectType;
    constraints: {
      duration_weeks: number;
      hours_per_week: number;
      solo: boolean;
      budget: string;
    };
  }) =>
    apiRequest<JobCreatedResponse>("/v1/projects/from-paper", {
      method: "POST",
      body: JSON.stringify(body),
    }),
  listProjects: () => apiRequest<ProjectSummaryOut[]>("/v1/projects"),
  getProject: (projectId: string) =>
    apiRequest<ProjectOut>(`/v1/projects/${projectId}`),
  updateProject: (
    projectId: string,
    body: { title?: string; status?: ProjectStatus },
  ) =>
    apiRequest<ProjectOut>(`/v1/projects/${projectId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
  updateTask: (
    projectId: string,
    taskId: string,
    body: { status: TaskStatus; description?: string },
  ) =>
    apiRequest<ProjectTaskOut>(`/v1/projects/${projectId}/tasks/${taskId}`, {
      method: "PATCH",
      body: JSON.stringify(body),
    }),
};
