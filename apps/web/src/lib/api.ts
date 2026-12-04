import type { ApiErrorResponse } from "@repro/shared";
import { getSupabaseBrowserClient } from "./supabase";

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
