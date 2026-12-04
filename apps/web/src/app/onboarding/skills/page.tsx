"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import { OnboardingSteps } from "@/components/onboarding-steps";
import {
  meApi,
  type SkillCategory,
  type SkillItem,
  type SkillProficiency,
} from "@/lib/api";

const COMMON_SKILLS: Array<{ name: string; category: SkillCategory }> = [
  { name: "Python", category: "language" },
  { name: "TypeScript", category: "language" },
  { name: "C++", category: "language" },
  { name: "PyTorch", category: "framework" },
  { name: "Next.js", category: "framework" },
  { name: "FastAPI", category: "framework" },
  { name: "Docker", category: "tool" },
  { name: "Linux", category: "tool" },
  { name: "SQL", category: "language" },
];

export default function OnboardingSkillsPage() {
  const router = useRouter();
  const [skills, setSkills] = useState<SkillItem[]>([
    { name: "Python", category: "language", proficiency: "comfortable" },
  ]);
  const [customName, setCustomName] = useState("");
  const [customCategory, setCustomCategory] = useState<SkillCategory>("language");
  const [customProficiency, setCustomProficiency] =
    useState<SkillProficiency>("basic");
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    meApi
      .getMe()
      .then((me) => {
        if (active && me.skills.length > 0) {
          setSkills(me.skills);
        }
      })
      .catch(() => {});
    return () => {
      active = false;
    };
  }, []);

  function addSkill(item: SkillItem) {
    setSkills((prev) => {
      const exists = prev.some(
        (s) => s.name.toLowerCase() === item.name.trim().toLowerCase(),
      );
      if (exists) return prev;
      return [...prev, { ...item, name: item.name.trim() }];
    });
  }

  function updateProficiency(name: string, proficiency: SkillProficiency) {
    setSkills((prev) =>
      prev.map((s) => (s.name === name ? { ...s, proficiency } : s)),
    );
  }

  function removeSkill(name: string) {
    setSkills((prev) => prev.filter((s) => s.name !== name));
  }

  function handleAddCustom() {
    if (!customName.trim()) return;
    addSkill({
      name: customName.trim(),
      category: customCategory,
      proficiency: customProficiency,
    });
    setCustomName("");
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    if (skills.length === 0) {
      setError("Add at least one skill so we can estimate paper buildability.");
      return;
    }
    setError(null);
    setSaving(true);
    try {
      await meApi.updateSkills(skills);
      router.push("/onboarding/interests");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not save skills.");
    } finally {
      setSaving(false);
    }
  }

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <OnboardingSteps current="/onboarding/skills" />

      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <h1 className="text-3xl font-bold">Technical Skills</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Add the languages, frameworks, and tools you know today. Used to highlight skill
            gaps—not to gate you out of stretch papers.
          </p>
        </div>

        <div className="space-y-2">
          <p className="font-mono text-xs font-bold uppercase">Quick add</p>
          <div className="flex flex-wrap gap-2">
            {COMMON_SKILLS.map((item) => {
              const selected = skills.some(
                (s) => s.name.toLowerCase() === item.name.toLowerCase(),
              );
              return (
                <button
                  key={item.name}
                  type="button"
                  onClick={() =>
                    selected
                      ? removeSkill(item.name)
                      : addSkill({ ...item, proficiency: "basic" })
                  }
                  className={`border-2 border-[var(--ink)] px-3 py-1 font-mono text-xs font-semibold ${
                    selected
                      ? "bg-[var(--acid)] text-[var(--ink)]"
                      : "bg-[var(--surface)] text-[var(--ink)]"
                  }`}
                >
                  {selected ? "✓ " : "+ "}
                  {item.name}
                </button>
              );
            })}
          </div>
        </div>

        <div className="grid gap-3 border-2 border-[var(--ink)] bg-[var(--paper)] p-4 sm:grid-cols-[1fr_auto_auto_auto] sm:items-end">
          <div className="space-y-1">
            <label htmlFor="custom-skill" className="block font-mono text-xs font-bold uppercase">
              Custom skill
            </label>
            <input
              id="custom-skill"
              type="text"
              value={customName}
              onChange={(e) => setCustomName(e.target.value)}
              placeholder="e.g. Rust, Wireshark, Hugging Face"
              className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-1.5 text-sm"
            />
          </div>
          <div className="space-y-1">
            <label htmlFor="custom-cat" className="block font-mono text-xs font-bold uppercase">
              Category
            </label>
            <select
              id="custom-cat"
              value={customCategory}
              onChange={(e) => setCustomCategory(e.target.value as SkillCategory)}
              className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1.5 text-sm"
            >
              <option value="language">Language</option>
              <option value="framework">Framework</option>
              <option value="tool">Tool</option>
              <option value="concept">Concept</option>
              <option value="hardware">Hardware</option>
            </select>
          </div>
          <div className="space-y-1">
            <label htmlFor="custom-prof" className="block font-mono text-xs font-bold uppercase">
              Level
            </label>
            <select
              id="custom-prof"
              value={customProficiency}
              onChange={(e) => setCustomProficiency(e.target.value as SkillProficiency)}
              className="border-2 border-[var(--ink)] bg-[var(--surface)] px-2 py-1.5 text-sm"
            >
              <option value="learning">Learning</option>
              <option value="basic">Basic</option>
              <option value="comfortable">Comfortable</option>
              <option value="advanced">Advanced</option>
            </select>
          </div>
          <button
            type="button"
            onClick={handleAddCustom}
            className="brutal-btn brutal-btn-secondary"
          >
            Add
          </button>
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-2">
            <p className="font-mono text-xs font-bold uppercase">
              Selected skills ({skills.length})
            </p>
            {skills.length === 0 ? (
              <p className="text-sm text-[var(--muted-ink)]">No skills added yet.</p>
            ) : (
              <ul className="space-y-2">
                {skills.map((skill) => (
                  <li
                    key={skill.name}
                    className="flex flex-wrap items-center justify-between gap-3 border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2"
                  >
                    <div>
                      <span className="font-semibold">{skill.name}</span>{" "}
                      <span className="font-mono text-xs uppercase text-[var(--muted-ink)]">
                        [{skill.category}]
                      </span>
                    </div>
                    <div className="flex items-center gap-2">
                      <select
                        aria-label={`Proficiency for ${skill.name}`}
                        value={skill.proficiency}
                        onChange={(e) =>
                          updateProficiency(skill.name, e.target.value as SkillProficiency)
                        }
                        className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-1 text-xs font-mono"
                      >
                        <option value="learning">learning</option>
                        <option value="basic">basic</option>
                        <option value="comfortable">comfortable</option>
                        <option value="advanced">advanced</option>
                      </select>
                      <button
                        type="button"
                        onClick={() => removeSkill(skill.name)}
                        className="border-2 border-[var(--ink)] bg-[var(--coral)] px-2 py-1 font-mono text-xs font-bold"
                      >
                        Remove
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}
          </div>

          {error && (
            <div
              role="alert"
              className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 text-sm font-medium"
            >
              {error}
            </div>
          )}

          <div className="flex flex-wrap justify-between gap-3">
            <Link href="/onboarding/profile" className="brutal-btn brutal-btn-secondary">
              Back
            </Link>
            <button type="submit" disabled={saving} className="brutal-btn brutal-btn-primary">
              {saving ? "Saving..." : "Save & Continue to Interests"}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
