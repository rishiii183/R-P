"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useMemo, useState, type FormEvent } from "react";
import {
  meApi,
  recommendationApi,
  type MeResponse,
  type RecommendationRunSummary,
} from "@/lib/api";
import { DOMAIN_OPTIONS } from "@/lib/constants";

const STARTER_TOPICS = [
  {
    topic: "Indirect prompt injection defense in RAG",
    domains: ["cybersecurity", "artificial_intelligence"],
  },
  {
    topic: "Multi-agent AI tool calling",
    domains: ["artificial_intelligence", "software_engineering"],
  },
  {
    topic: "Quantum circuit simulation with Qiskit",
    domains: ["artificial_intelligence"],
  },
  {
    topic: "Applied post-quantum cryptography",
    domains: ["cybersecurity"],
  },
  {
    topic: "Automated code review and static analysis",
    domains: ["software_engineering"],
  },
];

export default function DiscoverPage() {
  const router = useRouter();
  const [me, setMe] = useState<MeResponse | null>(null);
  const [recentRuns, setRecentRuns] = useState<RecommendationRunSummary[]>([]);
  const [topicOverride, setTopicOverride] = useState("");
  const [domains, setDomains] = useState<string[]>([]);
  const [windowYears, setWindowYears] = useState(2);
  const [maxResults, setMaxResults] = useState(6);
  const [mustHaveOa, setMustHaveOa] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    Promise.all([
      meApi.getMe().catch(() => null),
      recommendationApi.listRuns().catch(() => []),
    ]).then(([meData, runs]) => {
      if (!active) return;
      if (meData) {
        setMe(meData);
        if (meData.preferences?.publication_window_years) {
          setWindowYears(meData.preferences.publication_window_years);
        }
        if (meData.interests.length > 0) {
          setDomains(Array.from(new Set(meData.interests.map((i) => i.domain))));
        }
      }
      setRecentRuns(runs.slice(0, 3));
    });
    return () => {
      active = false;
    };
  }, []);

  function toggleDomain(key: string) {
    setDomains((prev) =>
      prev.includes(key) ? prev.filter((d) => d !== key) : [...prev, key],
    );
  }

  function applyPreset(preset: { topic: string; domains: string[] }) {
    setTopicOverride(preset.topic);
    setDomains(preset.domains);
  }

  const isBeginnerProfile =
    !me?.profile ||
    me.profile.academic_year <= 2 ||
    me.profile.domain_knowledge_level === "beginner" ||
    me.profile.domain_knowledge_level === "familiar";

  const previewQueries = useMemo(() => {
    const list: string[] = [];
    if (topicOverride.trim()) {
      list.push(topicOverride.trim());
    } else if (me && me.interests.length > 0) {
      for (const item of me.interests) {
        if (domains.length === 0 || domains.includes(item.domain)) {
          list.push(item.topic);
        }
        if (list.length >= 2) break;
      }
    }
    if (list.length === 0 && domains.length > 0) {
      list.push(domains.map((d) => d.replaceAll("_", " ")).join(" "));
    }
    if (list.length === 0) {
      list.push("computer science software engineering machine learning");
    }
    if (isBeginnerProfile) {
      list.push(`${list[0]} tutorial survey implementation`);
    }
    return list.slice(0, 3);
  }, [topicOverride, me, domains, isBeginnerProfile]);

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const created = await recommendationApi.createRun({
        topic_override: topicOverride.trim() || null,
        domains,
        publication_window_years: windowYears,
        must_have_open_access_full_text: mustHaveOa,
        max_results: maxResults,
      });
      router.push(`/discover/runs/${created.run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start discovery run.");
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <span className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2.5 py-0.5 font-mono text-xs font-bold uppercase">
              01 // Paper Discovery
            </span>
            <h1 className="text-3xl font-bold sm:text-4xl">Find Papers You Can Build</h1>
            <p className="max-w-xl text-sm text-[var(--muted-ink)]">
              Searches arXiv, Semantic Scholar, and OpenAlex live, then ranks up to {maxResults}{" "}
              papers using your academic readiness tier and buildability signals.
            </p>
          </div>

          {me?.profile && (
            <Link
              href="/settings/profile"
              className="border-2 border-[var(--ink)] bg-[var(--paper)] px-3 py-2 font-mono text-xs hover:bg-[var(--acid)] transition-colors"
            >
              <p className="font-bold uppercase">Calibrated For:</p>
              <p>
                Year {me.profile.academic_year} · {me.profile.domain_knowledge_level} ·{" "}
                {me.skills.length} skill(s)
              </p>
            </Link>
          )}
        </div>

        <form onSubmit={handleSubmit} className="space-y-6">
          <div className="space-y-2">
            <label htmlFor="topic-override" className="block font-mono text-xs font-bold uppercase">
              Focus topic (optional — refines your profile interests)
            </label>
            <input
              id="topic-override"
              type="text"
              value={topicOverride}
              onChange={(e) => setTopicOverride(e.target.value)}
              placeholder="e.g. indirect prompt injection defense in RAG"
              className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2.5 text-sm"
            />
            <div className="flex flex-wrap items-center gap-1.5 pt-1">
              <span className="font-mono text-[11px] font-bold uppercase text-[var(--muted-ink)] mr-1">
                Try preset:
              </span>
              {STARTER_TOPICS.map((preset) => (
                <button
                  key={preset.topic}
                  type="button"
                  onClick={() => applyPreset(preset)}
                  className={`border-2 border-[var(--ink)] px-2.5 py-1 font-mono text-[11px] font-semibold cursor-pointer transition-colors ${
                    topicOverride === preset.topic
                      ? "bg-[var(--acid)]"
                      : "bg-[var(--paper)] hover:bg-[var(--acid)]"
                  }`}
                >
                  {preset.topic}
                </button>
              ))}
            </div>
          </div>

          <div className="space-y-2">
            <p className="font-mono text-xs font-bold uppercase">Domains</p>
            <div className="flex flex-wrap gap-2">
              {DOMAIN_OPTIONS.map((opt) => {
                const selected = domains.includes(opt.key);
                return (
                  <button
                    key={opt.key}
                    type="button"
                    onClick={() => toggleDomain(opt.key)}
                    className={`border-2 border-[var(--ink)] px-3 py-1.5 font-mono text-xs font-bold cursor-pointer transition-transform active:translate-y-0.5 ${
                      selected
                        ? "bg-[var(--acid)] text-[var(--ink)] shadow-[2px_2px_0_#171717]"
                        : "bg-[var(--surface)] text-[var(--ink)] hover:bg-[var(--paper)]"
                    }`}
                  >
                    {selected ? "✓ " : "+ "}
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <label htmlFor="window-years" className="block font-mono text-xs font-bold uppercase">
                Paper Window
              </label>
              <select
                id="window-years"
                value={windowYears}
                onChange={(e) => setWindowYears(Number(e.target.value))}
                className="w-full px-3 py-2 text-sm"
              >
                <option value={1}>Last 1 year</option>
                <option value={2}>Last 2 years</option>
                <option value={3}>Last 3 years</option>
                <option value={5}>Last 5 years</option>
                <option value={15}>Last 15 years</option>
              </select>
            </div>

            <div className="space-y-1.5">
              <label htmlFor="max-results" className="block font-mono text-xs font-bold uppercase">
                Max Papers
              </label>
              <select
                id="max-results"
                value={maxResults}
                onChange={(e) => setMaxResults(Number(e.target.value))}
                className="w-full px-3 py-2 text-sm"
              >
                <option value={3}>Up to 3 papers (quick)</option>
                <option value={6}>Up to 6 papers (full)</option>
              </select>
            </div>

            <div className="flex items-end">
              <button
                type="button"
                aria-pressed={mustHaveOa}
                onClick={() => setMustHaveOa((prev) => !prev)}
                className={`w-full border-2 border-[var(--ink)] px-3 py-2 font-mono text-xs font-bold uppercase cursor-pointer ${
                  mustHaveOa
                    ? "bg-[var(--acid)] shadow-[2px_2px_0_#171717]"
                    : "bg-[var(--paper)]"
                }`}
              >
                {mustHaveOa ? "✓ Open-Access PDF Required" : "○ Any Access (OA Preferred)"}
              </button>
            </div>
          </div>

          <div className="border-2 border-[var(--ink)] bg-[#171717] p-4 text-[var(--surface)] space-y-2">
            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px] uppercase">
              <span className="font-bold text-[var(--acid)]">
                Live Search Plan Preview
              </span>
              <span>
                {isBeginnerProfile
                  ? "Readiness Guard: Beginner-friendly & survey framing active"
                  : "Readiness Guard: Standard research depth"}
              </span>
            </div>
            <div className="flex flex-wrap gap-2">
              {previewQueries.map((q) => (
                <span
                  key={q}
                  className="border border-[#3A3A3A] bg-[#242424] px-2.5 py-1 font-mono text-xs text-[var(--acid)]"
                >
                  &ldquo;{q}&rdquo;
                </span>
              ))}
            </div>
          </div>

          {error && (
            <div
              role="alert"
              className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 text-sm font-medium"
            >
              {error}
            </div>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="brutal-btn brutal-btn-primary w-full py-3 text-base cursor-pointer"
          >
            {submitting ? "Starting Search..." : "Run Personalised Discovery →"}
          </button>
        </form>
      </div>

      {recentRuns.length > 0 && (
        <section className="brutal-panel p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="font-mono text-xs font-bold uppercase">
              Jump Back Into Recent Runs
            </h2>
            <Link href="/dashboard" className="font-mono text-xs underline">
              View All
            </Link>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            {recentRuns.map((run) => (
              <Link
                key={run.run_id}
                href={`/discover/runs/${run.run_id}`}
                className="border-2 border-[var(--ink)] bg-[var(--paper)] p-3 font-mono text-xs hover:bg-[var(--acid)] transition-colors"
              >
                <p className="font-bold uppercase">
                  {run.status} · {run.recommendation_count} paper(s)
                </p>
                <p className="mt-1 text-[11px] text-[var(--muted-ink)]">
                  {run.date_window.from_date} → {run.date_window.to_date}
                </p>
              </Link>
            ))}
          </div>
        </section>
      )}
    </div>
  );
}
