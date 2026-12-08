"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { PaperDateLabels } from "@/components/paper-dates";
import {
  papersApi,
  savedPapersApi,
  type CanonicalPaper,
  type PaperFeedbackRequest,
} from "@/lib/api";

export default function PaperDetailPage() {
  const params = useParams<{ paperId: string }>();
  const paperId = params.paperId;

  const [paper, setPaper] = useState<CanonicalPaper | null>(null);
  const [isSaved, setIsSaved] = useState(false);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [feedback, setFeedback] = useState<PaperFeedbackRequest>({
    relevance: "relevant",
    difficulty_feedback: "right_level",
    would_build: true,
    reason: "",
  });
  const [feedbackSent, setFeedbackSent] = useState(false);

  useEffect(() => {
    let active = true;
    Promise.all([
      papersApi.getPaper(paperId),
      savedPapersApi.listSaved().catch(() => []),
    ])
      .then(([p, savedList]) => {
        if (!active) return;
        setPaper(p);
        setIsSaved(savedList.some((s) => s.canonical_id === paperId));
      })
      .catch((err) => {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Could not load paper.");
      })
      .finally(() => {
        if (active) setLoading(false);
      });
    return () => {
      active = false;
    };
  }, [paperId]);

  async function toggleSave() {
    if (!paper) return;
    if (isSaved) {
      await savedPapersApi.unsave(paper.canonical_id);
      setIsSaved(false);
    } else {
      await savedPapersApi.save(paper.canonical_id);
      setIsSaved(true);
    }
  }

  async function submitFeedback(e: FormEvent) {
    e.preventDefault();
    await papersApi.submitFeedback(paperId, {
      ...feedback,
      reason: feedback.reason?.trim() || null,
    });
    setFeedbackSent(true);
  }

  if (loading) {
    return (
      <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
        Loading paper metadata...
      </p>
    );
  }

  if (error || !paper) {
    return (
      <div className="brutal-card p-6 space-y-3">
        <p className="font-mono text-xs font-bold uppercase text-[var(--warning)]">
          Paper Unavailable
        </p>
        <p className="text-sm">{error || "Paper not found."}</p>
        <Link href="/discover" className="brutal-btn brutal-btn-primary">
          Back to Discover
        </Link>
      </div>
    );
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <article className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <div className="flex flex-wrap gap-2 font-mono text-xs font-bold uppercase">
            <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5">
              METADATA
            </span>
            {paper.is_preprint === true && (
              <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5">
                PREPRINT
              </span>
            )}
            <span className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-0.5">
              OA: {paper.open_access_status}
            </span>
          </div>

          <button
            type="button"
            onClick={toggleSave}
            className={`border-2 border-[var(--ink)] px-3 py-1 font-mono text-xs font-bold uppercase ${
              isSaved ? "bg-[var(--acid)]" : "bg-[var(--surface)]"
            }`}
          >
            {isSaved ? "Saved" : "Save Paper"}
          </button>
        </div>

        <div className="space-y-2">
          <h1 className="text-3xl font-bold leading-tight">{paper.title}</h1>
          {paper.authors.length > 0 && (
            <p className="text-sm text-[var(--muted-ink)]">
              {paper.authors.join(", ")}
              {paper.venue ? ` · ${paper.venue}` : ""}
            </p>
          )}
          <PaperDateLabels paper={paper} />
        </div>

        <section className="space-y-2 border-t-2 border-[var(--ink)] pt-4">
          <h2 className="font-mono text-xs font-bold uppercase">Abstract</h2>
          <p className="max-w-[72ch] text-base leading-relaxed">
            {paper.abstract || "Abstract not provided by metadata sources."}
          </p>
        </section>

        <section className="grid gap-4 border-t-2 border-[var(--ink)] pt-4 sm:grid-cols-2">
          <div className="space-y-1 font-mono text-xs">
            <h2 className="font-bold uppercase">Identifiers</h2>
            <p>DOI: {paper.doi ?? "not available"}</p>
            <p>arXiv: {paper.arxiv_id ?? "not available"}</p>
            <p>OpenAlex: {paper.openalex_id ?? "not available"}</p>
            <p>Semantic Scholar: {paper.semantic_scholar_id ?? "not available"}</p>
          </div>
          <div className="space-y-1 font-mono text-xs">
            <h2 className="font-bold uppercase">Provenance Sources</h2>
            {paper.metadata_sources.length > 0 ? (
              paper.metadata_sources.map((src) => (
                <p key={`${src.provider}-${src.provider_record_id}`}>
                  {src.provider}: {src.provider_record_id}
                </p>
              ))
            ) : (
              <p>Canonical store record</p>
            )}
          </div>
        </section>

        <div className="flex flex-wrap gap-3 border-t-2 border-[var(--ink)] pt-4">
          {paper.landing_page_url && (
            <a
              href={paper.landing_page_url}
              target="_blank"
              rel="noreferrer"
              className="brutal-btn brutal-btn-secondary"
            >
              Open Source Page
            </a>
          )}
          {paper.oa_pdf_url && (
            <a
              href={paper.oa_pdf_url}
              target="_blank"
              rel="noreferrer"
              className="brutal-btn brutal-btn-secondary"
            >
              Open Legal OA PDF
            </a>
          )}
          <Link
            href={`/papers/${paper.canonical_id}/analysis`}
            className="brutal-btn brutal-btn-secondary"
          >
            Analyse This Paper
          </Link>
          <Link
            href={`/projects/new?paperId=${paper.canonical_id}`}
            className="brutal-btn brutal-btn-primary"
          >
            Build a Project From This Paper
          </Link>
        </div>
      </article>

      <section className="brutal-panel p-6 space-y-4">
        <h2 className="font-mono text-xs font-bold uppercase">Recommendation Feedback</h2>
        {feedbackSent ? (
          <p className="border-2 border-[var(--ink)] bg-[var(--acid)] px-3 py-2 text-sm font-medium">
            Feedback recorded. Thank you for helping calibrate recommendations.
          </p>
        ) : (
          <form onSubmit={submitFeedback} className="grid gap-4 sm:grid-cols-3">
            <label className="space-y-1 font-mono text-xs font-bold uppercase">
              Relevance
              <select
                value={feedback.relevance}
                onChange={(e) =>
                  setFeedback({
                    ...feedback,
                    relevance: e.target.value as "relevant" | "not_relevant",
                  })
                }
                className="block w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1.5 font-sans text-sm font-normal"
              >
                <option value="relevant">Relevant</option>
                <option value="not_relevant">Not relevant</option>
              </select>
            </label>

            <label className="space-y-1 font-mono text-xs font-bold uppercase">
              Difficulty
              <select
                value={feedback.difficulty_feedback}
                onChange={(e) =>
                  setFeedback({
                    ...feedback,
                    difficulty_feedback: e.target.value as
                      | "too_easy"
                      | "right_level"
                      | "too_difficult",
                  })
                }
                className="block w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1.5 font-sans text-sm font-normal"
              >
                <option value="too_easy">Too easy</option>
                <option value="right_level">Right level</option>
                <option value="too_difficult">Too difficult</option>
              </select>
            </label>

            <div className="flex items-end">
              <button type="submit" className="brutal-btn brutal-btn-secondary w-full">
                Submit Feedback
              </button>
            </div>
          </form>
        )}
      </section>
    </div>
  );
}
