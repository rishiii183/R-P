export type EvidenceStatus =
  | "IN_PAPER"
  | "METADATA"
  | "INFERRED"
  | "NOT_FOUND"
  | "NEEDS_CHECK";

export type FitLabel = "strong_fit" | "good_fit" | "stretch";

export type DifficultyEstimate =
  | "accessible"
  | "intermediate"
  | "advanced"
  | "stretch";

export type JobStatus =
  | "queued"
  | "running"
  | "retrying"
  | "succeeded"
  | "failed"
  | "cancelled";

export interface ApiErrorDetail {
  code: string;
  message: string;
  retryable: boolean;
  request_id: string;
}

export interface ApiErrorResponse {
  error: ApiErrorDetail;
}

export interface HealthResponse {
  status: "ok" | "degraded";
  service: string;
  environment: string;
  version: string;
}

export interface ReadinessResponse {
  status: "ready" | "not_ready";
  checks: {
    database: "ok" | "unconfigured" | "error";
  };
}
