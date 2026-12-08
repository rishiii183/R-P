"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import {
  analysisApi,
  ApiClientError,
  jobsApi,
  type PaperAnalysisResult,
} from "@/lib/api";

const STAGE_LABELS: Record<string, string> = {
  queued: "Queued analysis job...",
  reading_paper: "Reading permitted paper text or abstract...",
  building_evidence_map: "Extracting structured facts and evidence map...",
  complete: "Complete",
  failed: "Failed",
};

export default function PaperAnalysisPage() {
  const params = useParams<{ paperId: string }>();
  const paperId = params.paperId;

  const [analysis, setAnalysis] = useState<PaperAnalysisResult | null>(null);
  const [stage, setStage] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const runAnalysis = useCallback(async () => {
    setError(null);
    setLoading(true);
    setStage("queued");
    try {
      const created = await analysisApi.startAnalysis(paperId, "full_if_available");
      for (;;) {
        const job = await jobsApi.getJob(created.job_id);
        setStage(job.progress_stage);
        if (job.status === "succeeded") {
          const result = await analysisApi.getAnalysis(paperId);
          setAnalysis(result);
          break;
        }
        if (job.status === "failed" || job.status === "cancelled") {
          throw new Error(job.error_message || "Analysis job failed.");
        }
        await new Promise((r) => setTimeout(r, 1000));
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not analyse paper.");
    } finally {
      setLoading(false);
    }
  }, [paperId]);

  useEffect(() => {
    let active = true;
    analysisApi
      .getAnalysis(paperId)
      .then((res) => {
        if (active) {
          setAnalysis(res);
          setLoading(false);
        }
      })
      .catch((err) => {
        if (!active) return;
        if (err instanceof ApiClientError && err.status === 404) {
          void runAnalysis();
        } else {
          setError(err instanceof Error ? err.message : "Could not load analysis.");
          setLoading(false);
        }
      });
    return () => {
      active = false;
    };
  }, [paperId, runAnalysis]);

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="brutal-card flex flex-wrap items-center justify-between gap-4 p-6">
        <div>
          <p className="font-mono text-xs font-bold uppercase text-[var(--muted-ink)]">
            Structured Paper Analysis
          </p>
          <h1 className="text-2xl font-bold sm:text-3xl">
            {analysis?.paper_identity.title || "Paper Evidence Breakdown"}
          </h1>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link href={`/papers/${paperId}`} className="brutal-btn brutal-btn-secondary">
            Paper Detail
          </Link>
          <button
            type="button"
            disabled={loading}
            onClick={() => void runAnalysis()}
            className="brutal-btn brutal-btn-secondary"
          >
            Re-analyse
          </button>
          <Link
            href={`/projects/new?paperId=${paperId}`}
            className="brutal-btn brutal-btn-primary"
          >
            Generate Blueprint
          </Link>
        </div>
      </div>

      {loading && (
        <div className="brutal-panel p-6 font-mono text-xs font-bold uppercase">
          {STAGE_LABELS[stage || "queued"] || stage}
        </div>
      )}

      {error && (
        <div role="alert" className="border-2 border-[var(--ink)] bg-[var(--coral)] p-4 text-sm">
          {error}
        </div>
      )}

      {analysis && (
        <div className="space-y-6">
          <div
            className={`border-2 border-[var(--ink)] p-4 text-sm ${
              analysis.evidence_mode === "full_text"
                ? "bg-[var(--acid)]"
                : "bg-[var(--paper)]"
            }`}
          >
            <p className="font-mono text-xs font-bold uppercase">
              EVIDENCE MODE:{" "}
              {analysis.evidence_mode === "full_text" ? "IN PAPER (FULL TEXT)" : "ABSTRACT ONLY"}
            </p>
            <p className="mt-1">{analysis.limitation_notice}</p>
          </div>

          <section className="brutal-card p-6 space-y-3">
            <div className="flex items-center justify-between">
              <h2 className="font-mono text-xs font-bold uppercase">Research Problem</h2>
              <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5 font-mono text-[11px] font-bold">
                {analysis.evidence_mode === "full_text" ? "IN PAPER" : "METADATA"}
              </span>
            </div>
            <p className="text-base">{analysis.research_problem.summary}</p>
          </section>

          <section className="brutal-card p-6 space-y-3">
            <h2 className="font-mono text-xs font-bold uppercase">Methodology</h2>
            <p className="text-base">{analysis.methodology.overview}</p>
            {analysis.methodology.components.length > 0 && (
              <ul className="list-disc pl-5 text-sm space-y-1">
                {analysis.methodology.components.map((comp, idx) => (
                  <li key={idx}>{comp}</li>
                ))}
              </ul>
            )}
          </section>

          <section className="grid gap-6 md:grid-cols-2">
            <div className="brutal-panel p-5 space-y-2">
              <h2 className="font-mono text-xs font-bold uppercase">Experiments & Compute</h2>
              <p className="font-mono text-xs">
                Compute requirements:{" "}
                <strong className="uppercase">{analysis.experiments.compute_requirements}</strong>
              </p>
              {analysis.experiments.compute_details && (
                <p className="text-sm">{analysis.experiments.compute_details}</p>
              )}
              {analysis.experiments.datasets.length > 0 && (
                <div>
                  <p className="font-mono text-xs font-bold uppercase mt-2">Datasets</p>
                  <ul className="list-disc pl-5 text-sm">
                    {analysis.experiments.datasets.map((d, i) => (
                      <li key={i}>{d}</li>
                    ))}
                  </ul>
                </div>
              )}
              {analysis.experiments.metrics.length > 0 && (
                <div>
                  <p className="font-mono text-xs font-bold uppercase mt-2">Metrics</p>
                  <ul className="list-disc pl-5 text-sm">
                    {analysis.experiments.metrics.map((m, i) => (
                      <li key={i}>{m}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="brutal-panel p-5 space-y-2">
              <h2 className="font-mono text-xs font-bold uppercase">
                Prerequisites & Missing Details
              </h2>
              <ul className="list-disc pl-5 text-sm space-y-1">
                {analysis.prerequisites.map((p, i) => (
                  <li key={i}>{p}</li>
                ))}
              </ul>
              {analysis.missing_information.length > 0 && (
                <div className="border-t-2 border-[var(--ink)] pt-3 mt-3 space-y-1">
                  <p className="font-mono text-xs font-bold uppercase text-[var(--warning)]">
                    NOT FOUND IN ACCESSIBLE TEXT
                  </p>
                  <ul className="list-disc pl-5 text-xs text-[var(--muted-ink)]">
                    {analysis.missing_information.map((m, i) => (
                      <li key={i}>{m}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          </section>

          <section className="brutal-card p-6 space-y-3">
            <h2 className="font-mono text-xs font-bold uppercase">
              Evidence Map ({analysis.evidence_map.length})
            </h2>
            <ul className="space-y-3">
              {analysis.evidence_map.map((ev) => (
                <li
                  key={ev.evidence_id}
                  className="border-2 border-[var(--ink)] bg-[var(--paper)] p-3 text-sm space-y-1"
                >
                  <div className="flex flex-wrap items-center gap-2 font-mono text-[11px] font-bold uppercase">
                    <span className="border border-[var(--ink)] bg-[var(--surface)] px-1.5 py-0.5">
                      {ev.evidence_id}
                    </span>
                    <span>{ev.claim_type}</span>
                    <span>· {ev.section}</span>
                    {ev.page !== null && <span>· p.{ev.page}</span>}
                  </div>
                  <p className="text-xs text-[var(--muted-ink)]">&ldquo;{ev.excerpt}&rdquo;</p>
                </li>
              ))}
            </ul>
          </section>
        </div>
      )}
    </div>
  );
}
