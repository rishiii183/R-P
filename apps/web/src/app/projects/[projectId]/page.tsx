"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { projectsApi, type ProjectOut, type TaskStatus } from "@/lib/api";

export default function ProjectWorkspacePage() {
  const params = useParams<{ projectId: string }>();
  const projectId = params.projectId;

  const [project, setProject] = useState<ProjectOut | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    projectsApi
      .getProject(projectId)
      .then((proj) => {
        if (active) setProject(proj);
      })
      .catch((err) => {
        if (active) setError(err instanceof Error ? err.message : "Could not load project.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [projectId]);

  async function handleTaskStatusChange(taskId: string, status: TaskStatus) {
    if (!project) return;
    const updated = await projectsApi.updateTask(project.id, taskId, { status });
    setProject((prev) =>
      prev
        ? {
            ...prev,
            tasks: prev.tasks.map((t) => (t.id === taskId ? updated : t)),
          }
        : null,
    );
  }

  if (loading) {
    return (
      <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
        Loading project workspace...
      </p>
    );
  }

  if (error || !project) {
    return (
      <div className="brutal-card p-6 space-y-3">
        <p className="text-sm">{error || "Project not found."}</p>
        <Link href="/projects" className="brutal-btn brutal-btn-primary">
          Back to Projects
        </Link>
      </div>
    );
  }

  const bp = project.blueprint;

  return (
    <div className="mx-auto max-w-5xl space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2 font-mono text-xs font-bold uppercase">
            <span className="border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5">
              {project.project_type.replaceAll("_", " ")}
            </span>
            <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5">
              {bp.model_provider} · {bp.model_name}
            </span>
          </div>
          <div className="flex gap-2">
            <Link href={`/papers/${project.paper_id}/analysis`} className="brutal-btn brutal-btn-secondary">
              Paper Analysis
            </Link>
            <Link href="/projects" className="brutal-btn brutal-btn-secondary">
              All Projects
            </Link>
          </div>
        </div>

        <h1 className="text-3xl font-bold">{project.title}</h1>
        <p className="text-base text-[var(--muted-ink)]">{bp.overview}</p>

        {bp.assumptions.length > 0 && (
          <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-3 text-xs space-y-1">
            <p className="font-mono font-bold uppercase text-[var(--warning)]">
              Assumptions & Scope Notes
            </p>
            <ul className="list-disc pl-5">
              {bp.assumptions.map((a, i) => (
                <li key={i}>{a}</li>
              ))}
            </ul>
          </div>
        )}
      </div>

      <section className="brutal-card p-6 space-y-4">
        <h2 className="font-mono text-sm font-bold uppercase">
          Interactive Milestones & Tasks
        </h2>
        <ul className="space-y-3">
          {project.tasks.map((task) => (
            <li
              key={task.id}
              className="flex flex-wrap items-center justify-between gap-4 border-2 border-[var(--ink)] bg-[var(--paper)] p-4"
            >
              <div className="space-y-1 max-w-2xl">
                <p className="font-bold">
                  {task.title}{" "}
                  {task.estimated_hours !== null && (
                    <span className="font-mono text-xs text-[var(--muted-ink)]">
                      ({task.estimated_hours}h)
                    </span>
                  )}
                </p>
                {task.description && (
                  <p className="text-sm text-[var(--muted-ink)]">{task.description}</p>
                )}
              </div>
              <select
                aria-label={`Status for ${task.title}`}
                value={task.status}
                onChange={(e) =>
                  void handleTaskStatusChange(task.id, e.target.value as TaskStatus)
                }
                className={`border-2 border-[var(--ink)] px-3 py-1.5 font-mono text-xs font-bold uppercase ${
                  task.status === "done" ? "bg-[var(--acid)]" : "bg-[var(--surface)]"
                }`}
              >
                <option value="todo">TODO</option>
                <option value="in_progress">IN PROGRESS</option>
                <option value="done">DONE</option>
                <option value="skipped">SKIPPED</option>
              </select>
            </li>
          ))}
        </ul>
      </section>

      <section className="brutal-card p-6 space-y-4">
        <h2 className="font-mono text-sm font-bold uppercase">
          Research-to-Build Mapping (Paper vs. Adaptation)
        </h2>
        <div className="overflow-x-auto">
          <table className="w-full border-collapse border-2 border-[var(--ink)] text-sm">
            <thead>
              <tr className="bg-[var(--ink)] text-[var(--surface)] font-mono text-xs uppercase text-left">
                <th className="p-2.5 border border-[var(--ink)]">Paper Evidence</th>
                <th className="p-2.5 border border-[var(--ink)]">Student Implementation</th>
                <th className="p-2.5 border border-[var(--ink)]">Classification</th>
              </tr>
            </thead>
            <tbody>
              {bp.research_to_build_mapping.map((row, idx) => (
                <tr key={idx} className="bg-[var(--surface)]">
                  <td className="p-2.5 border border-[var(--ink)]">{row.paper_evidence}</td>
                  <td className="p-2.5 border border-[var(--ink)]">{row.student_implementation}</td>
                  <td className="p-2.5 border border-[var(--ink)] font-mono text-xs font-bold uppercase">
                    {row.classification.replaceAll("_", " ")}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="grid gap-6 md:grid-cols-2">
        <div className="brutal-panel p-5 space-y-2">
          <h2 className="font-mono text-xs font-bold uppercase">Architecture & Stack</h2>
          <ul className="list-disc pl-5 text-sm space-y-1">
            {bp.architecture.components.map((c, i) => (
              <li key={i}>{c}</li>
            ))}
          </ul>
          <p className="font-mono text-xs font-bold uppercase pt-2">Recommended Stack</p>
          <ul className="list-disc pl-5 text-sm space-y-1">
            {bp.stack.map((s, i) => (
              <li key={i}>{s}</li>
            ))}
          </ul>
        </div>

        <div className="brutal-panel p-5 space-y-2">
          <h2 className="font-mono text-xs font-bold uppercase">Evaluation & Suggested Extensions</h2>
          <p className="font-mono text-xs font-bold uppercase">Baselines & Metrics</p>
          <ul className="list-disc pl-5 text-sm space-y-1">
            {bp.evaluation_plan.baselines.map((b, i) => (
              <li key={i}>{b}</li>
            ))}
            {bp.evaluation_plan.metrics.map((m, i) => (
              <li key={i}>{m}</li>
            ))}
          </ul>
          <p className="font-mono text-xs font-bold uppercase pt-2">
            Suggested Extensions (Not in Paper)
          </p>
          <ul className="list-disc pl-5 text-sm space-y-1">
            {bp.extensions.map((ext, i) => (
              <li key={i}>{ext}</li>
            ))}
          </ul>
        </div>
      </section>
    </div>
  );
}
