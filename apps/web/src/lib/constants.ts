import type {
  DomainKnowledgeLevel,
  SkillCategory,
  SkillItem,
} from "@/lib/api";

export const QUICK_SKILLS: ReadonlyArray<{
  name: string;
  category: SkillCategory;
}> = [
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

export const DOMAIN_OPTIONS: ReadonlyArray<{ key: string; label: string }> = [
  { key: "artificial_intelligence", label: "AI & Machine Learning" },
  { key: "cybersecurity", label: "Cybersecurity & Privacy" },
  { key: "software_engineering", label: "Software Engineering" },
  { key: "data_science", label: "Data Science & IR" },
  { key: "systems_networking", label: "Systems & Networking" },
];

export const TIER_INFO: Record<number, { name: string; desc: string }> = {
  1: {
    name: "TIER 1 // EXPLORER",
    desc: "Prioritizes tutorials, surveys, and beginner-friendly tool prototypes with vocabulary primers.",
  },
  2: {
    name: "TIER 2 // BUILDER",
    desc: "Matches applied ML/software/security papers with clear datasets and reproducible baselines.",
  },
  3: {
    name: "TIER 3 // RESEARCHER",
    desc: "Includes standard research architectures, ablations, and custom evaluations.",
  },
  4: {
    name: "TIER 4 // SPECIALIST",
    desc: "Unlocks advanced theory, proofs, and multi-stage research reproductions.",
  },
};

export function computeReadinessTier(
  year: number,
  level: DomainKnowledgeLevel,
  skills: SkillItem[],
): number {
  if (level === "beginner" && year <= 1) return 1;
  const base = year <= 1 ? 1 : year === 2 ? 2 : year === 3 ? 3 : 4;
  const adj: Record<DomainKnowledgeLevel, number> = {
    beginner: -1,
    familiar: 0,
    intermediate: 1,
    advanced: 2,
  };
  const strong = skills.filter(
    (s) => s.proficiency === "comfortable" || s.proficiency === "advanced",
  ).length;
  return Math.max(1, Math.min(4, base + adj[level] + (strong >= 4 ? 1 : 0)));
}
