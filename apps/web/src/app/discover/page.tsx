"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { meApi, recommendationApi } from "@/lib/api";

const DOMAIN_OPTIONS = [
  { key: "artificial_intelligence", label: "AI & Machine Learning" },
  { key: "cybersecurity", label: "Cybersecurity & Privacy" },
  { key: "software_engineering", label: "Software Engineering" },
  { key: "data_science", label: "Data Science & IR" },
  { key: "systems_networking", label: "Systems & Networking" },
];

export default function DiscoverPage() {
  const router = useRouter();
  const [topicOverride, setTopicOverride] = useState("");
  const [domains, setDomains] = useState<string[]>([]);
  const [windowYears, setWindowYears] = useState(2);
  const [mustHaveOa, setMustHaveOa] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((me) => {
        if (!active) return;
        if (me.preferences?.publication_window_years) {
          setWindowYears(me.preferences.publication_window_years);
        }
        if (me.interests.length > 0) {
          const uniqueDomains = Array.from(new Set(me.interests.map((i) => i.domain)));
          setDomains(uniqueDomains);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  function toggleDomain(key: string) {
    setDomains((prev) =>
      prev.includes(key) ? prev.filter((d) => d !== key) : [...prev, key],
    );
  }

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
        max_results: 6,
      });
      router.push(`/discover/runs/${created.run_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not start discovery run.");
      setSubmitting(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <span className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5 font-mono text-xs font-bold uppercase">
            01 // Paper Discovery
          </span>
          <h1 className="text-3xl font-bold">Find Papers You Can Build</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Searches arXiv, Semantic Scholar, and OpenAlex, then ranks up to 6 papers by topic
            relevance, skill fit, and buildability.
          </p>
        </div>

        <form onSubmit={handleSubmit} className="space-y-5">
          <div className="space-y-1.5">
            <label htmlFor="topic-override" className="block font-mono text-xs font-bold uppercase">
              Focus topic (optional — overrides or refines profile interests)
            </label>
            <input
              id="topic-override"
              type="text"
              value={topicOverride}
              onChange={(e) => setTopicOverride(e.target.value)}
              placeholder="e.g. indirect prompt injection defense in RAG"
              className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
            />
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
                    className={`border-2 border-[var(--ink)] px-3 py-1.5 font-mono text-xs font-semibold ${
                      selected
                        ? "bg-[var(--acid)] text-[var(--ink)]"
                        : "bg-[var(--surface)] text-[var(--ink)]"
                    }`}
                  >
                    {selected ? "✓ " : "+ "}
                    {opt.label}
                  </button>
                );
              })}
            </div>
          </div>

          <div className="grid gap-4 sm:grid-cols-2">
            <div className="space-y-1.5">
              <label htmlFor="window-years" className="block font-mono text-xs font-bold uppercase">
                Publication / submission window
              </label>
              <select
                id="window-years"
                value={windowYears}
                onChange={(e) => setWindowYears(Number(e.target.value))}
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              >
                <option value={1}>Last 1 year</option>
                <option value={2}>Last 2 years</option>
                <option value={3}>Last 3 years</option>
                <option value={5}>Last 5 years</option>
                <option value={15}>Last 15 years</option>
              </select>
            </div>

            <div className="flex items-end">
              <label className="flex items-center gap-2 border-2 border-[var(--ink)] bg-[var(--paper)] px-3 py-2 text-sm w-full">
                <input
                  type="checkbox"
                  checked={mustHaveOa}
                  onChange={(e) => setMustHaveOa(e.target.checked)}
                />
                Require open-access PDF link
              </label>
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
            className="brutal-btn brutal-btn-primary w-full"
          >
            {submitting ? "Starting Search..." : "Run Personalised Discovery"}
          </button>
        </form>
      </div>
    </div>
  );
}
