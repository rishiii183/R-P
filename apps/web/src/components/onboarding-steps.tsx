import Link from "next/link";

const STEPS = [
  { href: "/onboarding/profile", num: "01", label: "Academic Profile" },
  { href: "/onboarding/skills", num: "02", label: "Skills" },
  { href: "/onboarding/interests", num: "03", label: "Interests" },
  { href: "/onboarding/preferences", num: "04", label: "Preferences" },
];

export function OnboardingSteps({ current }: { current: string }) {
  return (
    <nav aria-label="Onboarding steps" className="grid gap-2 sm:grid-cols-4">
      {STEPS.map((step) => {
        const active = step.href === current;
        return (
          <Link
            key={step.href}
            href={step.href}
            aria-current={active ? "step" : undefined}
            className={`border-2 border-[var(--ink)] px-3 py-2 font-mono text-xs font-semibold uppercase ${
              active
                ? "bg-[var(--acid)] text-[var(--ink)] shadow-[var(--shadow-hard-sm)]"
                : "bg-[var(--surface)] text-[var(--muted-ink)] hover:text-[var(--ink)]"
            }`}
          >
            <span className="mr-1.5 font-bold">{step.num}</span>
            {step.label}
          </Link>
        );
      })}
    </nav>
  );
}
