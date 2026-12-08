"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { PaperDateLabels } from "@/components/paper-dates";
import {
  meApi,
  projectsApi,
  recommendationApi,
  savedPapersApi,
  type CanonicalPaper,
  type MeResponse,
  type ProjectSummaryOut,
  type RecommendationRunSummary,
} from "@/lib/api";

export default function DashboardPage() {
  const [me, setMe] = useState<MeResponse | null>(null);
  const [saved, setSaved] = useState<CanonicalPaper[]>([]);
  const [runs, setRuns] = useState<RecommendationRunSummary[]>([]);
  const [projects, setProjects] = useState<ProjectSummaryOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      meApi.getMe(),
      savedPapersApi.listSaved(),
      recommendationApi.listRuns(),
      projectsApi.listProjects(),
    ])
      .then(([meData, savedList, runList, projectList]) => {
        if (!active) return;
        setMe(meData);
        setSaved(savedList);
        setRuns(runList);
        setProjects(projectList);
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Could not load dashboard.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  async function handleUnsave(paperId: string) {
    await savedPapersApi.unsave(paperId);
    setSaved((prev) => prev.filter((p) => p.canonical_id !== paperId));
  }

  return (
    <div className="space-y-8">
      <div className="brutal-card flex flex-wrap items-center justify-between gap-4 p-6">
        <div>
          <h1 className="text-3xl font-bold">Student Dashboard</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Saved papers and recent recommendation runs.
          </p>
        </div>
        <Link href="/discover" className="brutal-btn brutal-btn-primary">
          New Discovery Run
        </Link>
      </div>

      {loading && (
        <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
          Loading saved papers and runs...
        </p>
      )}

      {error && (
        <div className="brutal-panel p-4 text-sm space-y-2">
          <p className="font-mono text-xs font-bold uppercase text-[var(--warning)]">
            Sign in required
          </p>
          <p>{error}</p>
          <Link href="/auth/sign-in" className="brutal-btn brutal-btn-primary">
            Sign In
          </Link>
        </div>
      )}

      {!loading && !error && (
        <div className="space-y-6">
          {me && !me.onboarding_complete && (
            <div className="border-2 border-[var(--ink)] bg-[var(--acid)] p-4 flex flex-wrap items-center justify-between gap-3">
              <div className="text-sm">
                <p className="font-mono text-xs font-bold uppercase">
                  Complete your profile for level-matched papers
                </p>
                <p>
                  Tell us your academic year, skills, and interests so we avoid recommending
                  papers far above or below your current level.
                </p>
              </div>
              <Link href="/onboarding/profile" className="brutal-btn brutal-btn-secondary">
                Complete Onboarding
              </Link>
            </div>
          )}
          <div className="grid gap-6 lg:grid-cols-2">
          <section className="brutal-card p-6 space-y-4">
            <h2 className="font-mono text-sm font-bold uppercase">
              Saved Papers ({saved.length})
            </h2>
            {saved.length === 0 ? (
              <p className="text-sm text-[var(--muted-ink)]">
                No saved papers yet. Run a discovery search and save candidates you want to
                inspect.
              </p>
            ) : (
              <ul className="space-y-3">
                {saved.map((paper) => (
                  <li
                    key={paper.canonical_id}
                    className="border-2 border-[var(--ink)] bg-[var(--paper)] p-4 space-y-2"
                  >
                    <Link
                      href={`/papers/${paper.canonical_id}`}
                      className="font-bold hover:underline"
                    >
                      {paper.title}
                    </Link>
                    <PaperDateLabels paper={paper} />
                    <div className="flex flex-wrap gap-2 pt-1">
                      <Link
                        href={`/papers/${paper.canonical_id}`}
                        className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2.5 py-1 font-mono text-xs font-bold uppercase"
                      >
                        Inspect
                      </Link>
                      <button
                        type="button"
                        onClick={() => handleUnsave(paper.canonical_id)}
                        className="border-2 border-[var(--ink)] bg-[var(--coral)] px-2.5 py-1 font-mono text-xs font-bold uppercase"
                      >
                        Remove
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </section>

          <section className="brutal-card p-6 space-y-4">
            <h2 className="font-mono text-sm font-bold uppercase">
              Recent Discovery Runs ({runs.length})
            </h2>
            {runs.length === 0 ? (
              <p className="text-sm text-[var(--muted-ink)]">
                No recommendation runs yet.
              </p>
            ) : (
              <ul className="space-y-3">
                {runs.map((run) => (
                  <li
                    key={run.run_id}
                    className="flex flex-wrap items-center justify-between gap-3 border-2 border-[var(--ink)] bg-[var(--paper)] p-4"
                  >
                    <div className="space-y-1 font-mono text-xs">
                      <p className="font-bold uppercase">
                        {run.status} · {run.recommendation_count} paper(s)
                      </p>
                      <p className="text-[var(--muted-ink)]">
                        Window: {run.date_window.from_date} → {run.date_window.to_date}
                      </p>
                    </div>
                    <Link
                      href={`/discover/runs/${run.run_id}`}
                      className="brutal-btn brutal-btn-secondary"
                    >
                      View
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
          </div>

          <section className="brutal-card p-6 space-y-4">
            <div className="flex items-center justify-between">
              <h2 className="font-mono text-sm font-bold uppercase">
                Active Projects ({projects.length})
              </h2>
              <Link href="/projects" className="font-mono text-xs underline">
                View All
              </Link>
            </div>
            {projects.length === 0 ? (
              <p className="text-sm text-[var(--muted-ink)]">
                No projects yet. Inspect a paper and generate a scoped blueprint.
              </p>
            ) : (
              <ul className="grid gap-3 sm:grid-cols-2">
                {projects.map((proj) => (
                  <li
                    key={proj.id}
                    className="flex items-center justify-between gap-3 border-2 border-[var(--ink)] bg-[var(--paper)] p-4"
                  >
                    <div className="space-y-1">
                      <p className="font-bold text-sm">{proj.title}</p>
                      <p className="font-mono text-xs text-[var(--muted-ink)]">
                        {proj.done_count}/{proj.task_count} tasks done
                      </p>
                    </div>
                    <Link
                      href={`/projects/${proj.id}`}
                      className="brutal-btn brutal-btn-secondary"
                    >
                      Open
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </section>
        </div>
      )}
    </div>
  );
}
