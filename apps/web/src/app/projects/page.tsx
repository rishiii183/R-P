"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import { projectsApi, type ProjectSummaryOut } from "@/lib/api";

export default function ProjectsListPage() {
  const [projects, setProjects] = useState<ProjectSummaryOut[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    projectsApi
      .listProjects()
      .then((list) => {
        if (active) setProjects(list);
      })
      .catch((err) => {
        if (active) {
          setError(err instanceof Error ? err.message : "Could not load projects.");
        }
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, []);

  return (
    <div className="space-y-6">
      <div className="brutal-card flex flex-wrap items-center justify-between gap-4 p-6">
        <div>
          <span className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5 font-mono text-xs font-bold uppercase">
            03 // Projects
          </span>
          <h1 className="mt-2 text-3xl font-bold">Your Project Blueprints</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Track milestones and inspect evidence-grounded build plans generated from papers.
          </p>
        </div>
        <Link href="/discover" className="brutal-btn brutal-btn-primary">
          Discover Papers
        </Link>
      </div>

      {loading && (
        <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
          Loading projects...
        </p>
      )}

      {error && (
        <div className="brutal-panel p-4 text-sm space-y-2">
          <p>{error}</p>
          <Link href="/auth/sign-in" className="brutal-btn brutal-btn-primary">
            Sign In
          </Link>
        </div>
      )}

      {!loading && !error && projects.length === 0 && (
        <div className="brutal-card p-6 space-y-3">
          <h2 className="text-xl font-bold">No project blueprints yet</h2>
          <p className="text-sm text-[var(--muted-ink)]">
            Discover a paper suited to your skills, inspect its analysis, and click &ldquo;Build
            a Project From This Paper&rdquo;.
          </p>
          <Link href="/discover" className="brutal-btn brutal-btn-primary">
            Start Discovery
          </Link>
        </div>
      )}

      <div className="grid gap-4 md:grid-cols-2">
        {projects.map((proj) => (
          <article key={proj.id} className="brutal-card p-5 flex flex-col justify-between gap-4">
            <div className="space-y-2">
              <div className="flex flex-wrap gap-2 font-mono text-[11px] font-bold uppercase">
                <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5">
                  {proj.project_type.replaceAll("_", " ")}
                </span>
                <span className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-0.5">
                  {proj.status}
                </span>
              </div>
              <h2 className="text-xl font-bold">{proj.title}</h2>
              <p className="font-mono text-xs text-[var(--muted-ink)]">
                TASKS COMPLETED: {proj.done_count} / {proj.task_count}
              </p>
            </div>

            <Link href={`/projects/${proj.id}`} className="brutal-btn brutal-btn-primary">
              Open Workspace
            </Link>
          </article>
        ))}
      </div>
    </div>
  );
}
