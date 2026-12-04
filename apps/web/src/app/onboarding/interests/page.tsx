"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { OnboardingSteps } from "@/components/onboarding-steps";
import { meApi, type InterestItem } from "@/lib/api";

const DOMAIN_OPTIONS = [
  { key: "artificial_intelligence", label: "Artificial Intelligence & ML" },
  { key: "cybersecurity", label: "Cybersecurity & Privacy" },
  { key: "software_engineering", label: "Software Engineering & DevTools" },
  { key: "data_science", label: "Data Science & Information Retrieval" },
  { key: "systems_networking", label: "Systems & Networking" },
];

export default function OnboardingInterestsPage() {
  const router = useRouter();
  const [interests, setInterests] = useState<InterestItem[]>([
    { domain: "artificial_intelligence", topic: "Retrieval-augmented generation", priority: 1 },
  ]);
  const [domain, setDomain] = useState(DOMAIN_OPTIONS[0].key);
  const [topic, setTopic] = useState("");
  const [priority, setPriority] = useState(2);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((me) => {
        if (active && me.interests.length > 0) {
          setInterests(me.interests);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  function addInterest() {
    if (!topic.trim()) return;
    setInterests((prev) => [
      ...prev,
      { domain, topic: topic.trim(), priority },
    ]);
    setTopic("");
  }

  function removeInterest(index: number) {
    setInterests((prev) => prev.filter((_, i) => i !== index));
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (interests.length === 0) {
      setError("Add at least one research interest.");
      return;
    }
    setError(null);
    setSaving(true);
    try {
      await meApi.updateInterests(interests);
      router.push("/onboarding/preferences");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save interests.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <OnboardingSteps current="/onboarding/interests" />

      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold">Research Interests</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Pick one or more computing domains and specific topics you want to explore.
          </p>
        </div>

        <div className="grid gap-3 border-2 border-[var(--ink)] bg-[var(--paper)] p-4 sm:grid-cols-[1fr_1.4fr_auto_auto] sm:items-end">
          <div className="space-y-1">
            <label htmlFor="domain-select" className="block font-mono text-xs font-bold uppercase">
              Domain
            </label>
            <select
              id="domain-select"
              value={domain}
              onChange={(e) => setDomain(e.target.value)}
              className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1.5 text-sm"
            >
              {DOMAIN_OPTIONS.map((opt) => (
                <option key={opt.key} value={opt.key}>
                  {opt.label}
                </option>
              ))}
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="topic-input" className="block font-mono text-xs font-bold uppercase">
              Topic
            </label>
            <input
              id="topic-input"
              type="text"
              value={topic}
              onChange={(e) => setTopic(e.target.value)}
              placeholder="e.g. Prompt injection detection"
              className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-1.5 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label htmlFor="priority-select" className="block font-mono text-xs font-bold uppercase">
              Priority
            </label>
            <select
              id="priority-select"
              value={priority}
              onChange={(e) => setPriority(Number(e.target.value))}
              className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1.5 text-sm"
            >
              <option value={1}>1 (Top)</option>
              <option value={2}>2 (High)</option>
              <option value={3}>3 (Medium)</option>
              <option value={4}>4 (Low)</option>
            </select>
          </div>
          <button
            type="button"
            onClick={addInterest}
            className="brutal-btn brutal-btn-secondary"
          >
            Add
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <ul className="space-y-2">
            {interests.map((item, idx) => (
              <li
                key={`${item.domain}-${item.topic}-${idx}`}
                className="flex flex-wrap items-center justify-between gap-3 border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2"
              >
                <div>
                  <span className="font-semibold">{item.topic}</span>{" "}
                  <span className="font-mono text-xs uppercase text-[var(--muted-ink)]">
                    [{item.domain} · P{item.priority}]
                  </span>
                </div>
                <button
                  type="button"
                  onClick={() => removeInterest(idx)}
                  className="border-2 border-[var(--ink)] bg-[var(--coral)] px-2 py-1 font-mono text-xs font-bold"
                >
                  Remove
                </button>
              </li>
            ))}
          </ul>

          {error && (
            <div
              role="alert"
              className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 text-sm font-medium"
            >
              {error}
            </div>
          )}

          <div className="flex flex-wrap justify-between gap-3">
            <Link href="/onboarding/skills" className="brutal-btn brutal-btn-secondary">
              Back
            </Link>
            <button type="submit" disabled={saving} className="brutal-btn brutal-btn-primary">
              {saving ? "Saving..." : "Save & Continue to Preferences"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
