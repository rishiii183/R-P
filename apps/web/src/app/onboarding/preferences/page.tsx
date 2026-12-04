"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { OnboardingSteps } from "@/components/onboarding-steps";
import {
  meApi,
  type BudgetPreference,
  type PreferencesData,
  type TeamPreference,
} from "@/lib/api";

const PROJECT_TYPE_OPTIONS = [
  { key: "prototype", label: "Core-method prototype" },
  { key: "research_reproduction", label: "Research reproduction attempt" },
  { key: "application", label: "Inspired application" },
  { key: "benchmark", label: "Benchmark / evaluation" },
  { key: "tool", label: "Developer or security tool" },
];

const DEFAULT_PREFS: PreferencesData = {
  publication_window_years: 2,
  project_types: ["prototype"],
  hours_per_week: 8,
  duration_weeks: 6,
  team_preference: "solo",
  budget_preference: "free_only",
  hardware_constraints: {
    gpu_available: false,
    cloud_available: false,
    notes: "",
  },
  include_preprints: true,
};

export default function OnboardingPreferencesPage() {
  const router = useRouter();
  const [prefs, setPrefs] = useState<PreferencesData>(DEFAULT_PREFS);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((me) => {
        if (active && me.preferences) {
          setPrefs(me.preferences);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  function toggleProjectType(key: string) {
    setPrefs((prev) => {
      const exists = prev.project_types.includes(key);
      return {
        ...prev,
        project_types: exists
          ? prev.project_types.filter((t) => t !== key)
          : [...prev.project_types, key],
      };
    });
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await meApi.updatePreferences({
        ...prefs,
        hardware_constraints: {
          ...prefs.hardware_constraints,
          notes: prefs.hardware_constraints.notes?.trim() || null,
        },
      });
      router.push("/settings/profile");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save preferences.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <OnboardingSteps current="/onboarding/preferences" />

      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold">Project Preferences & Constraints</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Set your preferred paper publication window, time budget, and hardware limits.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="space-y-2">
            <p className="font-mono text-xs font-bold uppercase">Desired project style</p>
            <div className="flex flex-wrap gap-2">
              {PROJECT_TYPE_OPTIONS.map((opt) => {
                const selected = prefs.project_types.includes(opt.key);
                return (
                  <button
                    key={opt.key}
                    type="button"
                    onClick={() => toggleProjectType(opt.key)}
                    className={`border-2 border-[var(--ink)] px-3 py-1.5 font-mono text-xs font-semibold ${
                      selected
                        ? "bg-[var(--acid)] text-[var(--ink)]"
                        : "bg-[var(--surface)] text-[var(--ink)]"
                    }`}
                  >
                    {selected ? "✓ " : "+ "}
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <label htmlFor="pub-window" className="block font-mono text-xs font-bold uppercase">
                Publication window
              </label>
              <select
                id="pub-window"
                value={prefs.publication_window_years}
                onChange={(e) =>
                  setPrefs({ ...prefs, publication_window_years: Number(e.target.value) })
                }
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              >
                <option value={1}>Last 1 year</option>
                <option value={2}>Last 2 years (default)</option>
                <option value={3}>Last 3 years</option>
                <option value={5}>Last 5 years</option>
                <option value={15}>Any recent (15 years)</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="hours-week" className="block font-mono text-xs font-bold uppercase">
                Hours / week
              </label>
              <input
                id="hours-week"
                type="number"
                min={1}
                max={80}
                value={prefs.hours_per_week ?? ""}
                onChange={(e) =>
                  setPrefs({
                    ...prefs,
                    hours_per_week: e.target.value ? Number(e.target.value) : null,
                  })
                }
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              />
            </div>

            <div className="space-y-1.5">
              <label htmlFor="duration-weeks" className="block font-mono text-xs font-bold uppercase">
                Duration (weeks)
              </label>
              <input
                id="duration-weeks"
                type="number"
                min={1}
                max={52}
                value={prefs.duration_weeks ?? ""}
                onChange={(e) =>
                  setPrefs({
                    ...prefs,
                    duration_weeks: e.target.value ? Number(e.target.value) : null,
                  })
                }
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              />
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="team-pref" className="block font-mono text-xs font-bold uppercase">
                Team mode
              </label>
              <select
                id="team-pref"
                value={prefs.team_preference}
                onChange={(e) =>
                  setPrefs({ ...prefs, team_preference: e.target.value as TeamPreference })
                }
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              >
                <option value="solo">Solo</option>
                <option value="team">Team</option>
                <option value="either">Either</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="budget-pref" className="block font-mono text-xs font-bold uppercase">
                Resource / budget
              </label>
              <select
                id="budget-pref"
                value={prefs.budget_preference}
                onChange={(e) =>
                  setPrefs({ ...prefs, budget_preference: e.target.value as BudgetPreference })
                }
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              >
                <option value="free_only">Free tools & compute only</option>
                <option value="low_cost">Low cost</option>
                <option value="cloud_credits">Cloud / student credits</option>
                <option value="flexible">Flexible</option>
              </select>
            </div>
          </div>

          <div className="space-y-2 border-2 border-[var(--ink)] bg-[var(--paper)] p-4">
            <p className="font-mono text-xs font-bold uppercase">Hardware & preprint options</p>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={prefs.hardware_constraints.gpu_available}
                onChange={(e) =>
                  setPrefs({
                    ...prefs,
                    hardware_constraints: {
                      ...prefs.hardware_constraints,
                      gpu_available: e.target.checked,
                    },
                  })
                }
              />
              Local GPU available
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={prefs.hardware_constraints.cloud_available}
                onChange={(e) =>
                  setPrefs({
                    ...prefs,
                    hardware_constraints: {
                      ...prefs.hardware_constraints,
                      cloud_available: e.target.checked,
                    },
                  })
                }
              />
              Cloud compute available
            </label>
            <label className="flex items-center gap-2 text-sm">
              <input
                type="checkbox"
                checked={prefs.include_preprints}
                onChange={(e) => setPrefs({ ...prefs, include_preprints: e.target.checked })}
              />
              Include preprints (labelled distinctly from peer-reviewed venues)
            </label>
          </div>

          {error && (
            <div
              role="alert"
              className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 text-sm font-medium"
            >
              {error}
            </div>
          )}

          <div className="flex flex-wrap justify-between gap-3">
            <Link href="/onboarding/interests" className="brutal-btn brutal-btn-secondary">
              Back
            </Link>
            <button type="submit" disabled={saving} className="brutal-btn brutal-btn-primary">
              {saving ? "Saving..." : "Finish Onboarding"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
