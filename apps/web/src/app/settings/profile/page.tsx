"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { meApi, type MeResponse } from "@/lib/api";
import { getSupabaseBrowserClient } from "@/lib/supabase";

export default function ProfileSettingsPage() {
  const router = useRouter();
  const [me, setMe] = useState<MeResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [confirmDelete, setConfirmDelete] = useState(false);
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((data) => {
        if (active) setMe(data);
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

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <h1 className="text-3xl font-bold">Student Profile & Settings</h1>
            <p className="text-sm text-[var(--muted-ink)]">
              Review what the recommendation engine uses and manage your data.
            </p>
          </div>
          <button
            type="button"
            onClick={handleSignOut}
            className="brutal-btn brutal-btn-secondary"
          >
            Sign Out
          </button>
        </div>

        {loading && (
          <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
            Loading profile...
          </p>
        )}

        {error && (
          <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-4 text-sm space-y-2">
            <p className="font-mono text-xs font-bold uppercase text-[var(--warning)]">
              Authentication Required
            </p>
            <p>{error}</p>
            <Link href="/auth/sign-in" className="brutal-btn brutal-btn-primary">
              Go to Sign In
            </Link>
          </div>
        )}

        {me && (
          <div className="space-y-6">
            <div className="flex flex-wrap items-center justify-between gap-3 border-2 border-[var(--ink)] bg-[var(--paper)] px-4 py-3">
              <div className="font-mono text-xs">
                <span className="font-bold uppercase">Status: </span>
                {me.onboarding_complete ? "READY FOR DISCOVERY" : "ONBOARDING INCOMPLETE"}
              </div>
              <Link href="/onboarding/profile" className="brutal-btn brutal-btn-primary">
                Edit Onboarding
              </Link>
            </div>

            <section className="brutal-panel p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="font-mono text-xs font-bold uppercase">01 Academic Profile</h2>
                <Link href="/onboarding/profile" className="font-mono text-xs underline">
                  Edit
                </Link>
              </div>
              {me.profile ? (
                <p className="text-sm">
                  {me.profile.degree_name} in {me.profile.branch_name} · Year{" "}
                  {me.profile.academic_year} · {me.profile.domain_knowledge_level}
                </p>
              ) : (
                <p className="text-sm text-[var(--muted-ink)]">Not set yet.</p>
              )}
            </section>

            <section className="brutal-panel p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="font-mono text-xs font-bold uppercase">
                  02 Skills ({me.skills.length})
                </h2>
                <Link href="/onboarding/skills" className="font-mono text-xs underline">
                  Edit
                </Link>
              </div>
              {me.skills.length > 0 ? (
                <div className="flex flex-wrap gap-2">
                  {me.skills.map((s) => (
                    <span
                      key={s.name}
                      className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5 font-mono text-xs"
                    >
                      {s.name} ({s.proficiency})
                    </span>
                  ))}
                </div>
              ) : (
                <p className="text-sm text-[var(--muted-ink)]">No skills added yet.</p>
              )}
            </section>

            <section className="brutal-panel p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="font-mono text-xs font-bold uppercase">
                  03 Interests ({me.interests.length})
                </h2>
                <Link href="/onboarding/interests" className="font-mono text-xs underline">
                  Edit
                </Link>
              </div>
              {me.interests.length > 0 ? (
                <ul className="space-y-1 text-sm">
                  {me.interests.map((item, idx) => (
                    <li key={`${item.topic}-${idx}`}>
                      {item.topic}{" "}
                      <span className="font-mono text-xs text-[var(--muted-ink)]">
                        [{item.domain}]
                      </span>
                    </li>
                  ))}
                </ul>
              ) : (
                <p className="text-sm text-[var(--muted-ink)]">No interests added yet.</p>
              )}
            </section>

            <section className="brutal-panel p-4 space-y-2">
              <div className="flex items-center justify-between">
                <h2 className="font-mono text-xs font-bold uppercase">04 Preferences</h2>
                <Link href="/onboarding/preferences" className="font-mono text-xs underline">
                  Edit
                </Link>
              </div>
              {me.preferences ? (
                <p className="text-sm">
                  Window: last {me.preferences.publication_window_years} year(s) · Team:{" "}
                  {me.preferences.team_preference} · Budget: {me.preferences.budget_preference}
                </p>
              ) : (
                <p className="text-sm text-[var(--muted-ink)]">Not set yet.</p>
              )}
            </section>

            <section className="border-2 border-[var(--ink)] bg-[var(--paper)] p-4 space-y-3">
              <h2 className="font-mono text-xs font-bold uppercase">Delete Profile Data</h2>
              <p className="text-sm text-[var(--muted-ink)]">
                Permanently delete your profile, skills, interests, preferences, saved papers,
                and projects.
              </p>
              {!confirmDelete ? (
                <button
                  type="button"
                  onClick={() => setConfirmDelete(true)}
                  className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-1.5 font-mono text-xs font-bold uppercase"
                >
                  Delete My Profile Data
                </button>
              ) : (
                <div className="flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    disabled={deleting}
                    onClick={handleDeleteAccountData}
                    className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-1.5 font-mono text-xs font-bold uppercase"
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
    </div>
  );
}
