"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useMemo, useState } from "react";
import { PaperDateLabels } from "@/components/paper-dates";
import {
  recommendationApi,
  savedPapersApi,
  type DifficultyEstimate,
  type FitLabel,
  type RecommendationRunSummary,
  type RecommendedPaperOut,
} from "@/lib/api";

const STAGE_LABELS: Record<string, string> = {
  queued: "Queued discovery run...",
  searching_sources: "Searching scholarly sources (arXiv, Semantic Scholar, OpenAlex)...",
  merging_duplicates: "Merging duplicate records and preserving dates...",
  ranking_for_profile: "Ranking candidates for your skills and constraints...",
  complete: "Complete",
  failed: "Failed",
};

const FIT_BADGE: Record<FitLabel, { label: string; bg: string }> = {
  strong_fit: { label: "STRONG FIT", bg: "bg-[var(--acid)]" },
  good_fit: { label: "GOOD FIT", bg: "bg-[var(--paper)]" },
  stretch: { label: "STRETCH", bg: "bg-[var(--coral)]" },
};

const DIFFICULTY_RANK: Record<DifficultyEstimate, number> = {
  accessible: 1,
  intermediate: 2,
  advanced: 3,
  stretch: 4,
};

const GENRE_LABELS: Record<string, string> = {
  survey_tutorial: "SURVEY / TUTORIAL",
  applied_tool: "APPLIED TOOL / MVP",
  benchmark_dataset: "BENCHMARK / DATASET",
  theory_proof: "THEORY / PROOFS",
  general: "RESEARCH PAPER",
};

export default function RecommendationRunPage() {
  const params = useParams<{ runId: string }>();
  const runId = params.runId;

  const [summary, setSummary] = useState<RecommendationRunSummary | null>(null);
  const [results, setResults] = useState<RecommendedPaperOut[]>([]);
  const [savedIds, setSavedIds] = useState<Set<string>>(new Set());
  const [sortBy, setSortBy] = useState<"best_fit" | "newest" | "easiest">("best_fit");
  const [fitFilter, setFitFilter] = useState<string>("all");
  const [oaOnly, setOaOnly] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    let timer: ReturnType<typeof setTimeout> | null = null;

    async function poll() {
      try {
        const run = await recommendationApi.getRun(runId);
        if (!active) return;
        setSummary(run);

        if (run.status === "succeeded") {
          const [recs, saved] = await Promise.all([
            recommendationApi.getRunResults(runId),
            savedPapersApi.listSaved().catch(() => []),
          ]);
          if (!active) return;
          setResults(recs);
          setSavedIds(new Set(saved.map((p) => p.canonical_id)));
          return;
        }

        if (run.status === "failed" || run.status === "cancelled") {
          setError(run.error_message || "Recommendation run failed.");
          return;
        }

        timer = setTimeout(poll, 1200);
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Could not load run status.");
      }
    }

    poll();
    return () => {
      active = false;
      if (timer) clearTimeout(timer);
    };
  }, [runId]);

  async function toggleSave(paperId: string) {
    const isSaved = savedIds.has(paperId);
    try {
      if (isSaved) {
        await savedPapersApi.unsave(paperId);
        setSavedIds((prev) => {
          const next = new Set(prev);
          next.delete(paperId);
          return next;
        });
      } else {
        await savedPapersApi.save(paperId);
        setSavedIds((prev) => new Set(prev).add(paperId));
      }
    } catch {
      // Ignore transient UI toggle errors
    }
  }

  const displayedResults = useMemo(() => {
    let list = [...results];
    if (fitFilter !== "all") {
      list = list.filter((r) => r.fit_label === fitFilter);
    }
    if (oaOnly) {
      list = list.filter((r) => r.paper.open_access_status === "open_access");
    }
    if (sortBy === "newest") {
      list.sort((a, b) => {
        const da =
          a.paper.publisher_publication_date ||
          a.paper.first_submitted_at ||
          String(a.paper.publication_year ?? "");
        const db =
          b.paper.publisher_publication_date ||
          b.paper.first_submitted_at ||
          String(b.paper.publication_year ?? "");
        return db.localeCompare(da);
      });
    } else if (sortBy === "easiest") {
      list.sort(
        (a, b) =>
          DIFFICULTY_RANK[a.difficulty_estimate] - DIFFICULTY_RANK[b.difficulty_estimate],
      );
    } else {
      list.sort((a, b) => a.rank_position - b.rank_position);
    }
    return list;
  }, [results, fitFilter, oaOnly, sortBy]);

  return (
    <div className="space-y-6">
      <div className="brutal-card p-6 space-y-4">
        <div className="flex flex-wrap items-center justify-between gap-4">
          <div>
            <p className="font-mono text-xs font-bold uppercase text-[var(--muted-ink)]">
              Recommendation Run
            </p>
            <h1 className="text-2xl font-bold sm:text-3xl">
              {summary?.status === "succeeded"
                ? `Up to 6 Matched Papers (${summary.recommendation_count} found)`
                : "Finding Relevant Research..."}
            </h1>
          </div>
          <Link href="/discover" className="brutal-btn brutal-btn-secondary">
            New Search
          </Link>
        </div>

        {summary && (
          <div className="flex flex-wrap gap-3 font-mono text-xs">
            <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2.5 py-1">
              WINDOW: {summary.date_window.from_date} → {summary.date_window.to_date}
            </span>
            {summary.sources_used.length > 0 && (
              <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2.5 py-1">
                SOURCES: {summary.sources_used.join(", ")}
              </span>
            )}
            {summary.sources_unavailable.length > 0 && (
              <span className="border-2 border-[var(--ink)] bg-[var(--coral)] px-2.5 py-1">
                UNAVAILABLE: {summary.sources_unavailable.join(", ")}
              </span>
            )}
          </div>
        )}

        {summary && summary.status !== "succeeded" && summary.status !== "failed" && (
          <div className="border-2 border-[var(--ink)] bg-[var(--acid)] px-4 py-3 font-mono text-xs font-bold">
            {STAGE_LABELS[summary.progress_stage] || summary.progress_stage}
          </div>
        )}

        {error && (
          <div role="alert" className="border-2 border-[var(--ink)] bg-[var(--coral)] p-4 text-sm">
            {error}
          </div>
        )}
      </div>

      {summary?.status === "succeeded" && results.length > 0 && (
        <div className="brutal-panel flex flex-wrap items-center justify-between gap-4 p-4">
          <div className="flex flex-wrap items-center gap-3">
            <label className="font-mono text-xs font-bold uppercase">
              Sort:
              <select
                value={sortBy}
                onChange={(e) => setSortBy(e.target.value as "best_fit" | "newest" | "easiest")}
                className="ml-2 border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1"
              >
                <option value="best_fit">Best fit</option>
                <option value="newest">Newest</option>
                <option value="easiest">Easiest to build</option>
              </select>
            </label>

            <label className="font-mono text-xs font-bold uppercase">
              Fit:
              <select
                value={fitFilter}
                onChange={(e) => setFitFilter(e.target.value)}
                className="ml-2 border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1"
              >
                <option value="all">All</option>
                <option value="strong_fit">Strong fit</option>
                <option value="good_fit">Good fit</option>
                <option value="stretch">Stretch</option>
              </select>
            </label>
          </div>

          <label className="flex items-center gap-2 font-mono text-xs font-bold uppercase">
            <input
              type="checkbox"
              checked={oaOnly}
              onChange={(e) => setOaOnly(e.target.checked)}
            />
            Open Access Only
          </label>
        </div>
      )}

      {summary?.status === "succeeded" && displayedResults.length === 0 && (
        <div className="brutal-card p-6 space-y-3">
          <h2 className="text-xl font-bold">No qualifying papers matched your constraints</h2>
          <p className="text-sm text-[var(--muted-ink)]">
            We do not pad results with poor matches. Try broadening your publication window or
            research topics.
          </p>
          <Link href="/discover" className="brutal-btn brutal-btn-primary">
            Adjust Discovery Filters
          </Link>
        </div>
      )}

      <div className="space-y-5">
        {displayedResults.map((item) => {
          const fit = FIT_BADGE[item.fit_label];
          const isSaved = savedIds.has(item.paper.canonical_id);
          return (
            <article key={item.paper.canonical_id} className="brutal-card p-6 space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div className="flex flex-wrap items-center gap-2 font-mono text-xs font-bold uppercase">
                  <span className="border-2 border-[var(--ink)] bg-[var(--ink)] px-2 py-0.5 text-[var(--surface)]">
                    #{item.rank_position}
                  </span>
                  <span className={`border-2 border-[var(--ink)] px-2 py-0.5 ${fit.bg}`}>
                    {fit.label}
                  </span>
                  <span className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-0.5">
                    DIFFICULTY: {item.difficulty_estimate}
                  </span>
                  <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5">
                    {GENRE_LABELS[item.paper_genre] ?? "RESEARCH PAPER"}
                  </span>
                  <span className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-0.5">
                    LEVEL {item.paper_complexity_tier}/4 (YOUR TIER {item.student_readiness_tier}/4)
                  </span>
                  {item.paper.is_preprint === true && (
                    <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5">
                      PREPRINT
                    </span>
                  )}
                </div>

                <button
                  type="button"
                  onClick={() => toggleSave(item.paper.canonical_id)}
                  className={`border-2 border-[var(--ink)] px-3 py-1 font-mono text-xs font-bold uppercase ${
                    isSaved ? "bg-[var(--acid)]" : "bg-[var(--surface)]"
                  }`}
                >
                  {isSaved ? "Saved" : "Save Paper"}
                </button>
              </div>

              <div className="space-y-1.5">
                <h2 className="text-2xl font-bold leading-snug">
                  <Link
                    href={`/papers/${item.paper.canonical_id}`}
                    className="hover:underline"
                  >
                    {item.paper.title}
                  </Link>
                </h2>
                {item.paper.authors.length > 0 && (
                  <p className="text-sm text-[var(--muted-ink)]">
                    {item.paper.authors.slice(0, 5).join(", ")}
                    {item.paper.authors.length > 5 ? " et al." : ""}
                    {item.paper.venue ? ` · ${item.paper.venue}` : ""}
                  </p>
                )}
                <PaperDateLabels paper={item.paper} />
              </div>

              <div className="grid gap-4 border-t-2 border-[var(--ink)] pt-4 md:grid-cols-2">
                <div className="space-y-1.5">
                  <p className="font-mono text-xs font-bold uppercase">Why this paper fits</p>
                  <ul className="list-disc pl-5 text-sm space-y-1">
                    {item.why_recommended.map((reason) => (
                      <li key={reason}>{reason}</li>
                    ))}
                  </ul>
                </div>

                <div className="space-y-2">
                  <p className="font-mono text-xs font-bold uppercase">Buildability evidence</p>
                  <div className="flex flex-wrap gap-1.5 font-mono text-[11px] uppercase">
                    {(
                      [
                        ["Method", item.buildability.method_clarity],
                        ["Dataset", item.buildability.dataset],
                        ["Code", item.buildability.code],
                        ["Compute", item.buildability.compute],
                        ["OA", item.buildability.open_access],
                      ] as const
                    ).map(([label, status]) => (
                      <span
                        key={label}
                        className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5"
                      >
                        {label}: {status}
                      </span>
                    ))}
                  </div>
                  {item.skill_gaps.length > 0 && (
                    <p className="text-xs text-[var(--muted-ink)]">
                      <strong>Skill gaps:</strong>{" "}
                      {item.skill_gaps.map((g) => `${g.skill} (${g.gap})`).join(", ")}
                    </p>
                  )}
                </div>
              </div>

              {item.vocabulary_primer.length > 0 && (
                <div className="border-t-2 border-[var(--ink)] pt-3 space-y-2">
                  <p className="font-mono text-xs font-bold uppercase">
                    Key Terms to Know Before Reading
                  </p>
                  <div className="grid gap-2 sm:grid-cols-2">
                    {item.vocabulary_primer.map((vocab) => (
                      <div
                        key={vocab.term}
                        className="border-2 border-[var(--ink)] bg-[var(--paper)] p-2.5 text-xs"
                      >
                        <p className="font-bold">{vocab.term}</p>
                        <p className="text-[var(--muted-ink)]">{vocab.plain_explanation}</p>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="flex flex-wrap items-center justify-between gap-3 border-t-2 border-[var(--ink)] pt-3">
                <p className="text-xs text-[var(--muted-ink)]">
                  <strong>Caveat:</strong> {item.important_caveat}
                </p>
                <div className="flex flex-wrap gap-2">
                  {item.paper.landing_page_url && (
                    <a
                      href={item.paper.landing_page_url}
                      target="_blank"
                      rel="noreferrer"
                      className="brutal-btn brutal-btn-secondary"
                    >
                      Source Link
                    </a>
                  )}
                  <Link
                    href={`/papers/${item.paper.canonical_id}`}
                    className="brutal-btn brutal-btn-primary"
                  >
                    Inspect Paper
                  </Link>
                </div>
              </div>
            </article>
          );
        })}
      </div>
    </div>
  );
}
