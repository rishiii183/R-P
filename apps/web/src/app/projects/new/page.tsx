"use client";

import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState, type FormEvent } from "react";
import {
  jobsApi,
  meApi,
  projectsApi,
  type ProjectType,
} from "@/lib/api";

function NewProjectForm() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const paperId = searchParams.get("paperId") ?? "";

  const [projectType, setProjectType] = useState<ProjectType>("core_method_prototype");
  const [durationWeeks, setDurationWeeks] = useState(6);
  const [hoursPerWeek, setHoursPerWeek] = useState(8);
  const [solo, setSolo] = useState(true);
  const [budget, setBudget] = useState("free_only");
  const [stage, setStage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    meApi
      .getMe()
      .then((me) => {
        if (me.preferences) {
          if (me.preferences.duration_weeks) setDurationWeeks(me.preferences.duration_weeks);
          if (me.preferences.hours_per_week) setHoursPerWeek(me.preferences.hours_per_week);
          setSolo(me.preferences.team_preference !== "team");
          setBudget(me.preferences.budget_preference);
        }
      })
      .catch(() => {});
  }, []);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (!paperId) {
      setError("Select a paper from Discover first.");
      return;
    }
    setError(null);
    setStage("queued");
    try {
      const created = await projectsApi.createFromPaper({
        paper_id: paperId,
        project_type: projectType,
        constraints: {
          duration_weeks: durationWeeks,
          hours_per_week: hoursPerWeek,
          solo,
          budget,
        },
      });
      for (;;) {
        const job = await jobsApi.getJob(created.job_id);
        setStage(job.progress_stage);
        if (job.status === "succeeded" && job.result_reference) {
          router.push(`/projects/${job.result_reference}`);
          return;
        }
        if (job.status === "failed" || job.status === "cancelled") {
          throw new Error(job.error_message || "Blueprint generation failed.");
        }
        await new Promise((r) => setTimeout(r, 1000));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate blueprint.");
      setStage(null);
    }
  }

  return (
    <div className="mx-auto max-w-2xl space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <span className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5 font-mono text-xs font-bold uppercase">
            Blueprint Generator
          </span>
          <h1 className="text-3xl font-bold">Configure Project Scope</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Tailors milestones, architecture, and adaptations to your time budget and hardware.
          </p>
        </div>

        {!paperId ? (
          <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-4 text-sm space-y-3">
            <p>No paper selected. Pick a paper from your discovery results first.</p>
            <Link href="/discover" className="brutal-btn brutal-btn-primary">
              Go to Discover
            </Link>
          </div>
        ) : (
          <form onSubmit={handleSubmit} className="space-y-5">
            <div className="space-y-1.5">
              <label htmlFor="project-type" className="block font-mono text-xs font-bold uppercase">
                Project build type
              </label>
              <select
                id="project-type"
                value={projectType}
                onChange={(e) => setProjectType(e.target.value as ProjectType)}
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              >
                <option value="core_method_prototype">
                  Core-method prototype (recommended MVP)
                </option>
                <option value="inspired_application">
                  Inspired application (apply idea to a new setting)
                </option>
                <option value="extension">
                  Extension (add new experiment beyond paper)
                </option>
                <option value="faithful_reproduction_attempt">
                  Faithful reproduction attempt (requires full text & setup)
                </option>
              </select>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="duration" className="block font-mono text-xs font-bold uppercase">
                  Duration (weeks)
                </label>
                <input
                  id="duration"
                  type="number"
                  min={1}
                  max={52}
                  value={durationWeeks}
                  onChange={(e) => setDurationWeeks(Number(e.target.value))}
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                />
              </div>
              <div className="space-y-1.5">
                <label htmlFor="hours" className="block font-mono text-xs font-bold uppercase">
                  Hours / week
                </label>
                <input
                  id="hours"
                  type="number"
                  min={1}
                  max={80}
                  value={hoursPerWeek}
                  onChange={(e) => setHoursPerWeek(Number(e.target.value))}
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                />
              </div>
            </div>

            <div className="grid gap-4 sm:grid-cols-2">
              <div className="space-y-1.5">
                <label htmlFor="budget" className="block font-mono text-xs font-bold uppercase">
                  Resource / budget
                </label>
                <select
                  id="budget"
                  value={budget}
                  onChange={(e) => setBudget(e.target.value)}
                  className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
                >
                  <option value="free_only">Free tools & CPU only</option>
                  <option value="low_cost">Low cost</option>
                  <option value="cloud_credits">Cloud / student credits</option>
                  <option value="flexible">Flexible</option>
                </select>
              </div>
              <div className="flex items-end">
                <label className="flex items-center gap-2 border-2 border-[var(--ink)] bg-[var(--paper)] px-3 py-2 text-sm w-full">
                  <input
                    type="checkbox"
                    checked={solo}
                    onChange={(e) => setSolo(e.target.checked)}
                  />
                  Solo build
                </label>
              </div>
            </div>

            {stage && (
              <div className="border-2 border-[var(--ink)] bg-[var(--acid)] px-3 py-2 font-mono text-xs font-bold uppercase">
                Stage: {stage.replaceAll("_", " ")}...
              </div>
            )}

            {error && (
              <div role="alert" className="border-2 border-[var(--ink)] bg-[var(--coral)] p-3 text-sm">
                {error}
              </div>
            )}

            <button
              type="submit"
              disabled={Boolean(stage)}
              className="brutal-btn brutal-btn-primary w-full"
            >
              {stage ? "Generating Project Blueprint..." : "Generate Project Blueprint"}
            </button>
          </form>
        )}
      </div>
    </div>
  );
}

export default function NewProjectPage() {
  return (
    <Suspense
      fallback={
        <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
          Loading blueprint configurator...
        </p>
      }
    >
      <NewProjectForm />
    </Suspense>
  );
}
