"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  meApi,
  type BudgetPreference,
  type DomainKnowledgeLevel,
  type InterestItem,
  type MeResponse,
  type PreferencesData,
  type ProfileData,
  type SkillCategory,
  type SkillItem,
  type SkillProficiency,
  type TeamPreference,
} from "@/lib/api";
import {
  computeReadinessTier,
  DOMAIN_OPTIONS,
  QUICK_SKILLS,
  TIER_INFO,
} from "@/lib/constants";
import { getSupabaseBrowserClient } from "@/lib/supabase";

export default function ProfileSettingsPage() {
  const router = useRouter();
  const [me, setMe] = useState<MeResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [notice, setNotice] = useState<string | null>(null);

  const [profile, setProfile] = useState<ProfileData>({
    display_name: "",
    degree_name: "B.Tech",
    branch_name: "Computer Science",
    institution_name: "",
    academic_year: 1,
    domain_knowledge_level: "beginner",
    profile_notes: "",
  });
  const [skills, setSkills] = useState<SkillItem[]>([]);
  const [newSkillName, setNewSkillName] = useState("");
  const [newSkillCategory, setNewSkillCategory] =
    useState<SkillCategory>("language");
  const [interests, setInterests] = useState<InterestItem[]>([]);
  const [newDomain, setNewDomain] = useState(DOMAIN_OPTIONS[0].key);
  const [newTopic, setNewTopic] = useState("");
  const [newPriority, setNewPriority] = useState(1);

  const [prefs, setPrefs] = useState<PreferencesData>({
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
  });

  const [savingSection, setSavingSection] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((data) => {
        if (!active) return;
        setMe(data);
        if (data.profile) {
          setProfile({
            display_name: data.profile.display_name ?? "",
            degree_name: data.profile.degree_name,
            branch_name: data.profile.branch_name,
            institution_name: data.profile.institution_name ?? "",
            academic_year: data.profile.academic_year,
            domain_knowledge_level: data.profile.domain_knowledge_level,
            profile_notes: data.profile.profile_notes ?? "",
          });
        }
        setSkills(data.skills);
        setInterests(data.interests);
        if (data.preferences) {
          setPrefs(data.preferences);
        }
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Could not load profile.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  const readinessTier = useMemo(
    () =>
      computeReadinessTier(
        profile.academic_year,
        profile.domain_knowledge_level,
        skills,
      ),
    [profile.academic_year, profile.domain_knowledge_level, skills],
  );

  const completedSteps = useMemo(() => {
    let count = 0;
    if (me?.profile) count += 1;
    if (skills.length > 0) count += 1;
    if (interests.length > 0) count += 1;
    if (me?.preferences) count += 1;
    return count;
  }, [me, skills.length, interests.length]);

  function flashNotice(msg: string) {
    setNotice(msg);
    setTimeout(() => setNotice(null), 3000);
  }

  async function saveProfile(e: FormEvent) {
    e.preventDefault();
    setSavingSection("profile");
    setError(null);
    try {
      const saved = await meApi.updateProfile({
        ...profile,
        display_name: profile.display_name?.trim() || null,
        institution_name: profile.institution_name?.trim() || null,
        profile_notes: profile.profile_notes?.trim() || null,
      });
      setMe((prev) => (prev ? { ...prev, profile: saved } : prev));
      flashNotice("Academic profile updated.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save profile.");
    } finally {
      setSavingSection(null);
    }
  }

  async function persistSkills(nextSkills: SkillItem[]) {
    setSkills(nextSkills);
    setSavingSection("skills");
    setError(null);
    try {
      const saved = await meApi.updateSkills(nextSkills);
      setSkills(saved);
      flashNotice("Skills saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update skills.");
    } finally {
      setSavingSection(null);
    }
  }

  function handleQuickToggleSkill(item: { name: string; category: SkillCategory }) {
    const exists = skills.some(
      (s) => s.name.toLowerCase() === item.name.toLowerCase(),
    );
    const next = exists
      ? skills.filter((s) => s.name.toLowerCase() !== item.name.toLowerCase())
      : [...skills, { ...item, proficiency: "basic" as SkillProficiency }];
    void persistSkills(next);
  }

  function handleAddCustomSkill() {
    const trimmed = newSkillName.trim();
    if (!trimmed) return;
    if (skills.some((s) => s.name.toLowerCase() === trimmed.toLowerCase())) {
      setNewSkillName("");
      return;
    }
    const next = [
      ...skills,
      {
        name: trimmed,
        category: newSkillCategory,
        proficiency: "basic" as SkillProficiency,
      },
    ];
    setNewSkillName("");
    void persistSkills(next);
  }

  async function persistInterests(nextInterests: InterestItem[]) {
    setInterests(nextInterests);
    setSavingSection("interests");
    setError(null);
    try {
      const saved = await meApi.updateInterests(nextInterests);
      setInterests(saved);
      flashNotice("Interests saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not update interests.");
    } finally {
      setSavingSection(null);
    }
  }

  function handleAddInterest() {
    const trimmed = newTopic.trim();
    if (!trimmed) return;
    const next = [
      ...interests,
      { domain: newDomain, topic: trimmed, priority: newPriority },
    ];
    setNewTopic("");
    void persistInterests(next);
  }

  async function savePreferences(e: FormEvent) {
    e.preventDefault();
    setSavingSection("preferences");
    setError(null);
    try {
      const saved = await meApi.updatePreferences({
        ...prefs,
        hardware_constraints: {
          ...prefs.hardware_constraints,
          notes: prefs.hardware_constraints.notes?.trim() || null,
        },
      });
      setMe((prev) => (prev ? { ...prev, preferences: saved } : prev));
      flashNotice("Project preferences saved.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save preferences.");
    } finally {
      setSavingSection(null);
    }
  }

  async function handleSignOut() {
    const supabase = getSupabaseBrowserClient();
    if (supabase) {
      await supabase.auth.signOut();
    }
    router.push("/auth/sign-in");
  }

  async function handleDeleteAccountData() {
    setDeleting(true);
    setError(null);
    try {
      await meApi.deleteMe();
      const supabase = getSupabaseBrowserClient();
      if (supabase) {
        await supabase.auth.signOut();
      }
      router.push("/");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to delete profile data.");
    } finally {
      setDeleting(false);
    }
  }

  const tier = TIER_INFO[readinessTier];

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <span className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5 font-mono text-xs font-bold uppercase">
              04 // Interactive Student Profile
            </span>
            <h1 className="mt-2 text-3xl font-bold">Student Profile &amp; Readiness</h1>
            <p className="text-sm text-[var(--muted-ink)]">
              Edit your academic context, skills, and interests inline—watch your Readiness Tier
              update live.
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <Link href="/discover" className="brutal-btn brutal-btn-primary">
              Run Discovery →
            </Link>
            <button
              type="button"
              onClick={handleSignOut}
              className="brutal-btn brutal-btn-secondary"
            >
              Sign Out
            </button>
          </div>
        </div>

        {notice && (
          <div
            role="status"
            className="border-2 border-[var(--ink)] bg-[var(--acid)] px-4 py-2 font-mono text-xs font-bold uppercase"
          >
            ✓ {notice}
          </div>
        )}

        {error && (
          <div
            role="alert"
            className="border-2 border-[var(--ink)] bg-[var(--coral)] p-4 text-sm space-y-2"
          >
            <p className="font-bold">{error}</p>
            {error.toLowerCase().includes("signed in") && (
              <Link href="/auth/sign-in" className="brutal-btn brutal-btn-secondary">
                Go to Sign In
              </Link>
            )}
          </div>
        )}

        {!loading && me && (
          <div className="grid gap-4 sm:grid-cols-[1.3fr_0.7fr]">
            <div className="border-2 border-[var(--ink)] bg-[#5B3BFF] p-4 text-[var(--surface)] shadow-[4px_4px_0_#171717]">
              <p className="font-mono text-xs font-bold uppercase text-[var(--acid)]">
                Live Paper Readiness
              </p>
              <p className="mt-1 font-mono text-lg font-extrabold">{tier.name}</p>
              <p className="mt-1 text-xs text-[#EAE6FF]">{tier.desc}</p>
            </div>

            <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-4 flex flex-col justify-between">
              <div className="flex items-center justify-between font-mono text-xs font-bold uppercase">
                <span>Profile Completeness</span>
                <span>{completedSteps}/4</span>
              </div>
              <div className="grid grid-cols-4 gap-1.5 py-2">
                {[1, 2, 3, 4].map((step) => (
                  <div
                    key={step}
                    className={`h-3 border-2 border-[var(--ink)] ${
                      step <= completedSteps ? "bg-[var(--acid)]" : "bg-[var(--surface)]"
                    }`}
                  />
                ))}
              </div>
              <p className="font-mono text-[11px] text-[var(--muted-ink)]">
                {me.email ?? "Signed-in student"}
              </p>
            </div>
          </div>
        )}
      </div>

      {loading && (
        <div className="brutal-panel p-6 font-mono text-xs uppercase text-[var(--muted-ink)]">
          Loading your student profile...
        </div>
      )}

      {!loading && me && (
        <div className="space-y-6">
          {/* 01 Academic Context */}
          <form onSubmit={saveProfile} className="brutal-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-mono text-sm font-bold uppercase">01 Academic Context</h2>
              <button
                type="submit"
                disabled={savingSection === "profile"}
                className="brutal-btn brutal-btn-primary"
              >
                {savingSection === "profile" ? "Saving..." : "Save Profile"}
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Display name
                <input
                  type="text"
                  value={profile.display_name ?? ""}
                  onChange={(e) =>
                    setProfile({ ...profile, display_name: e.target.value })
                  }
                  placeholder="Optional"
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 font-sans text-sm font-normal"
                />
              </label>

              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Degree &amp; branch
                <div className="grid grid-cols-2 gap-2">
                  <input
                    type="text"
                    required
                    value={profile.degree_name}
                    onChange={(e) =>
                      setProfile({ ...profile, degree_name: e.target.value })
                    }
                    className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 font-sans text-sm font-normal"
                  />
                  <input
                    type="text"
                    required
                    value={profile.branch_name}
                    onChange={(e) =>
                      setProfile({ ...profile, branch_name: e.target.value })
                    }
                    className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 font-sans text-sm font-normal"
                  />
                </div>
              </label>

              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Academic Year
                <select
                  value={profile.academic_year}
                  onChange={(e) =>
                    setProfile({ ...profile, academic_year: Number(e.target.value) })
                  }
                  className="w-full px-3 py-2 font-sans text-sm font-normal"
                >
                  <option value={1}>1st year</option>
                  <option value={2}>2nd year</option>
                  <option value={3}>3rd year</option>
                  <option value={4}>4th year</option>
                  <option value={5}>Postgraduate / Other</option>
                </select>
              </label>

              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Research Familiarity
                <select
                  value={profile.domain_knowledge_level}
                  onChange={(e) =>
                    setProfile({
                      ...profile,
                      domain_knowledge_level: e.target.value as DomainKnowledgeLevel,
                    })
                  }
                  className="w-full px-3 py-2 font-sans text-sm font-normal"
                >
                  <option value="beginner">Beginner (new to papers)</option>
                  <option value="familiar">Familiar (read a few papers)</option>
                  <option value="intermediate">Intermediate (built prototypes)</option>
                  <option value="advanced">Advanced (research experience)</option>
                </select>
              </label>
            </div>
          </form>

          {/* 02 Interactive Skills */}
          <section className="brutal-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-mono text-sm font-bold uppercase">
                02 Technical Skills ({skills.length})
              </h2>
              {savingSection === "skills" && (
                <span className="font-mono text-xs uppercase text-[var(--muted-ink)]">
                  Saving...
                </span>
              )}
            </div>

            <div className="flex flex-wrap gap-2">
              {QUICK_SKILLS.map((item) => {
                const active = skills.some(
                  (s) => s.name.toLowerCase() === item.name.toLowerCase(),
                );
                return (
                  <button
                    key={item.name}
                    type="button"
                    onClick={() => handleQuickToggleSkill(item)}
                    className={`border-2 border-[var(--ink)] px-3 py-1 font-mono text-xs font-bold cursor-pointer ${
                      active ? "bg-[var(--acid)]" : "bg-[var(--paper)]"
                    }`}
                  >
                    {active ? "✓ " : "+ "}
                    {item.name}
                  </button>
                );
              })}
            </div>

            <div className="grid gap-2 sm:grid-cols-[1fr_auto_auto]">
              <input
                type="text"
                value={newSkillName}
                onChange={(e) => setNewSkillName(e.target.value)}
                placeholder="Add custom skill (e.g. Qiskit, Rust, LangGraph)"
                className="border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-1.5 text-sm"
              />
              <select
                value={newSkillCategory}
                onChange={(e) => setNewSkillCategory(e.target.value as SkillCategory)}
                className="px-3 py-1.5 text-sm"
              >
                <option value="language">Language</option>
                <option value="framework">Framework</option>
                <option value="tool">Tool</option>
                <option value="concept">Concept</option>
                <option value="hardware">Hardware</option>
              </select>
              <button
                type="button"
                onClick={handleAddCustomSkill}
                className="brutal-btn brutal-btn-secondary"
              >
                Add Skill
              </button>
            </div>

            {skills.length > 0 && (
              <ul className="space-y-2">
                {skills.map((s) => (
                  <li
                    key={s.name}
                    className="flex flex-wrap items-center justify-between gap-2 border-2 border-[var(--ink)] bg-[var(--paper)] px-3 py-2"
                  >
                    <span className="text-sm font-bold">
                      {s.name}{" "}
                      <span className="font-mono text-xs font-normal text-[var(--muted-ink)]">
                        [{s.category}]
                      </span>
                    </span>
                    <div className="flex items-center gap-2">
                      <select
                        aria-label={`Proficiency for ${s.name}`}
                        value={s.proficiency}
                        onChange={(e) => {
                          const next = skills.map((item) =>
                            item.name === s.name
                              ? {
                                  ...item,
                                  proficiency: e.target.value as SkillProficiency,
                                }
                              : item,
                          );
                          void persistSkills(next);
                        }}
                        className="px-2 py-1 font-mono text-xs"
                      >
                        <option value="learning">learning</option>
                        <option value="basic">basic</option>
                        <option value="comfortable">comfortable</option>
                        <option value="advanced">advanced</option>
                      </select>
                      <button
                        type="button"
                        onClick={() =>
                          void persistSkills(skills.filter((item) => item.name !== s.name))
                        }
                        className="border-2 border-[var(--ink)] bg-[var(--coral)] px-2 py-1 font-mono text-xs font-bold uppercase cursor-pointer"
                      >
                        ×
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* 03 Interactive Research Interests */}
          <section className="brutal-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-mono text-sm font-bold uppercase">
                03 Research Interests ({interests.length})
              </h2>
              {savingSection === "interests" && (
                <span className="font-mono text-xs uppercase text-[var(--muted-ink)]">
                  Saving...
                </span>
              )}
            </div>

            <div className="grid gap-2 sm:grid-cols-[1fr_1.4fr_auto_auto]">
              <select
                value={newDomain}
                onChange={(e) => setNewDomain(e.target.value)}
                className="px-2 py-1.5 text-sm"
              >
                {DOMAIN_OPTIONS.map((opt) => (
                  <option key={opt.key} value={opt.key}>
                    {opt.label}
                  </option>
                ))}
              </select>
              <input
                type="text"
                value={newTopic}
                onChange={(e) => setNewTopic(e.target.value)}
                placeholder="e.g. Quantum computing, AI agent teaming"
                className="border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-1.5 text-sm"
              />
              <select
                value={newPriority}
                onChange={(e) => setNewPriority(Number(e.target.value))}
                className="px-2 py-1.5 text-sm"
              >
                <option value={1}>P1 (Top)</option>
                <option value={2}>P2</option>
                <option value={3}>P3</option>
              </select>
              <button
                type="button"
                onClick={handleAddInterest}
                className="brutal-btn brutal-btn-secondary"
              >
                Add
              </button>
            </div>

            {interests.length > 0 && (
              <ul className="space-y-2">
                {interests.map((item, idx) => (
                  <li
                    key={`${item.topic}-${idx}`}
                    className="flex flex-wrap items-center justify-between gap-2 border-2 border-[var(--ink)] bg-[var(--paper)] px-3 py-2"
                  >
                    <span className="text-sm font-semibold">
                      {item.topic}{" "}
                      <span className="font-mono text-xs font-normal text-[var(--muted-ink)]">
                        [{item.domain} · P{item.priority}]
                      </span>
                    </span>
                    <button
                      type="button"
                      onClick={() =>
                        void persistInterests(interests.filter((_, i) => i !== idx))
                      }
                      className="border-2 border-[var(--ink)] bg-[var(--coral)] px-2 py-1 font-mono text-xs font-bold uppercase cursor-pointer"
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </section>

          {/* 04 Project Preferences */}
          <form onSubmit={savePreferences} className="brutal-card p-6 space-y-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h2 className="font-mono text-sm font-bold uppercase">04 Project Preferences</h2>
              <button
                type="submit"
                disabled={savingSection === "preferences"}
                className="brutal-btn brutal-btn-primary"
              >
                {savingSection === "preferences" ? "Saving..." : "Save Preferences"}
              </button>
            </div>

            <div className="grid gap-4 sm:grid-cols-3">
              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Paper Window
                <select
                  value={prefs.publication_window_years}
                  onChange={(e) =>
                    setPrefs({
                      ...prefs,
                      publication_window_years: Number(e.target.value),
                    })
                  }
                  className="w-full px-3 py-2 font-sans text-sm font-normal"
                >
                  <option value={1}>Last 1 year</option>
                  <option value={2}>Last 2 years</option>
                  <option value={3}>Last 3 years</option>
                  <option value={5}>Last 5 years</option>
                  <option value={15}>Last 15 years</option>
                </select>
              </label>

              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Team Mode
                <select
                  value={prefs.team_preference}
                  onChange={(e) =>
                    setPrefs({
                      ...prefs,
                      team_preference: e.target.value as TeamPreference,
                    })
                  }
                  className="w-full px-3 py-2 font-sans text-sm font-normal"
                >
                  <option value="solo">Solo</option>
                  <option value="team">Team</option>
                  <option value="either">Either</option>
                </select>
              </label>

              <label className="space-y-1 font-mono text-xs font-bold uppercase">
                Budget / Hardware
                <select
                  value={prefs.budget_preference}
                  onChange={(e) =>
                    setPrefs({
                      ...prefs,
                      budget_preference: e.target.value as BudgetPreference,
                    })
                  }
                  className="w-full px-3 py-2 font-sans text-sm font-normal"
                >
                  <option value="free_only">Free tools &amp; CPU only</option>
                  <option value="low_cost">Low cost</option>
                  <option value="cloud_credits">Cloud credits</option>
                  <option value="flexible">Flexible</option>
                </select>
              </label>
            </div>

            <div className="flex flex-wrap gap-6 border-2 border-[var(--ink)] bg-[var(--paper)] p-3 text-sm">
              <label className="flex items-center gap-2">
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
              <label className="flex items-center gap-2">
                <input
                  type="checkbox"
                  checked={prefs.include_preprints}
                  onChange={(e) =>
                    setPrefs({ ...prefs, include_preprints: e.target.checked })
                  }
                />
                Include preprints
              </label>
            </div>
          </form>

          {/* Delete Account Data */}
          <section className="border-2 border-[var(--ink)] bg-[var(--paper)] p-5 space-y-3">
            <h2 className="font-mono text-xs font-bold uppercase">Delete Profile Data</h2>
            <p className="text-sm text-[var(--muted-ink)]">
              Permanently delete your profile, skills, interests, preferences, saved papers, and
              projects.
            </p>
            {!confirmDelete ? (
              <button
                type="button"
                onClick={() => setConfirmDelete(true)}
                className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-1.5 font-mono text-xs font-bold uppercase cursor-pointer"
              >
                Delete My Profile Data
              </button>
            ) : (
              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  disabled={deleting}
                  onClick={handleDeleteAccountData}
                  className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-1.5 font-mono text-xs font-bold uppercase cursor-pointer"
                >
                  {deleting ? "Deleting..." : "Confirm Permanent Delete"}
                </button>
                <button
                  type="button"
                  onClick={() => setConfirmDelete(false)}
                  className="brutal-btn brutal-btn-secondary"
                >
                  Cancel
                </button>
              </div>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
