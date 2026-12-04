"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { OnboardingSteps } from "@/components/onboarding-steps";
import {
  meApi,
  type DomainKnowledgeLevel,
  type ProfileData,
} from "@/lib/api";

const INITIAL_FORM: ProfileData = {
  display_name: "",
  degree_name: "B.Tech",
  branch_name: "Computer Science",
  institution_name: "",
  academic_year: 2,
  domain_knowledge_level: "beginner",
  profile_notes: "",
};

export default function OnboardingProfilePage() {
  const router = useRouter();
  const [form, setForm] = useState<ProfileData>(INITIAL_FORM);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((me) => {
        if (!active || !me.profile) return;
        setForm({
          display_name: me.profile.display_name ?? "",
          degree_name: me.profile.degree_name,
          branch_name: me.profile.branch_name,
          institution_name: me.profile.institution_name ?? "",
          academic_year: me.profile.academic_year,
          domain_knowledge_level: me.profile.domain_knowledge_level,
          profile_notes: me.profile.profile_notes ?? "",
        });
      })
      .catch(() => {
        // User may not be signed in yet or profile may not exist.
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSaving(true);
    try {
      await meApi.updateProfile({
        ...form,
        display_name: form.display_name?.trim() || null,
        institution_name: form.institution_name?.trim() || null,
        profile_notes: form.profile_notes?.trim() || null,
      });
      router.push("/onboarding/skills");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save profile.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <OnboardingSteps current="/onboarding/profile" />

      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold">Academic Context</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Your current academic year helps calibrate prerequisite explanations. It is stored
            separately from your preferred paper publication window.
          </p>
        </div>

        {loading ? (
          <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
            Loading saved profile...
          </p>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="display_name" className="block font-mono text-xs font-bold uppercase">
                  Display name (optional)
                </label>
                <input
                  id="display_name"
                  type="text"
                  value={form.display_name ?? ""}
                  onChange={(e) => setForm({ ...form, display_name: e.target.value })}
                  placeholder="Preferred name"
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="institution_name" className="block font-mono text-xs font-bold uppercase">
                  University / institution (optional)
                </label>
                <input
                  id="institution_name"
                  type="text"
                  value={form.institution_name ?? ""}
                  onChange={(e) => setForm({ ...form, institution_name: e.target.value })}
                  placeholder="Optional context; never used for ranking"
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="degree_name" className="block font-mono text-xs font-bold uppercase">
                  Degree *
                </label>
                <input
                  id="degree_name"
                  type="text"
                  required
                  value={form.degree_name}
                  onChange={(e) => setForm({ ...form, degree_name: e.target.value })}
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                />
              </div>

              <div className="space-y-1.5">
                <label htmlFor="branch_name" className="block font-mono text-xs font-bold uppercase">
                  Branch / major *
                </label>
                <input
                  id="branch_name"
                  type="text"
                  required
                  value={form.branch_name}
                  onChange={(e) => setForm({ ...form, branch_name: e.target.value })}
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="academic_year" className="block font-mono text-xs font-bold uppercase">
                  Current academic year *
                </label>
                <select
                  id="academic_year"
                  value={form.academic_year}
                  onChange={(e) => setForm({ ...form, academic_year: Number(e.target.value) })}
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                >
                  <option value={1}>1st year</option>
                  <option value={2}>2nd year</option>
                  <option value={3}>3rd year</option>
                  <option value={4}>4th year</option>
                  <option value={5}>Postgraduate / Other</option>
                </select>
              </div>

              <div className="space-y-1.5">
                <label
                  htmlFor="domain_knowledge_level"
                  className="block font-mono text-xs font-bold uppercase"
                >
                  Research familiarity *
                </label>
                <select
                  id="domain_knowledge_level"
                  value={form.domain_knowledge_level}
                  onChange={(e) =>
                    setForm({
                      ...form,
                      domain_knowledge_level: e.target.value as DomainKnowledgeLevel,
                    })
                  }
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                >
                  <option value="beginner">Beginner (new to reading papers)</option>
                  <option value="familiar">Familiar (read a few papers)</option>
                  <option value="intermediate">Intermediate (built course/lab prototypes)</option>
                  <option value="advanced">Advanced (prior research experience)</option>
                </select>
              </div>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="profile_notes" className="block font-mono text-xs font-bold uppercase">
                Optional context notes
              </label>
              <textarea
                id="profile_notes"
                rows={3}
                value={form.profile_notes ?? ""}
                onChange={(e) => setForm({ ...form, profile_notes: e.target.value })}
                placeholder="Example: Building a 6-week capstone project solo."
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              />
            </div>

            {error && (
              <div
                role="alert"
                className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 text-sm font-medium"
              >
                {error}
              </div>
            )}

            <div className="flex justify-end">
              <button
                type="submit"
                disabled={saving}
                className="brutal-btn brutal-btn-primary"
              >
                {saving ? "Saving..." : "Save & Continue to Skills"}
              </button>
            </div>
          </form>
        )}
      </div>
    </div>
  );
}
