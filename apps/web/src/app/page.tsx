import Link from "next/link";

const WORKFLOW_STEPS = [
  {
    step: "01",
    title: "Student Profile",
    description:
      "Capture your academic year, skills, domains, and hardware/time constraints separately from paper dates.",
    tag: "METADATA",
  },
  {
    step: "02",
    title: "Up to 6 Ranked Papers",
    description:
      "Retrieve real records from arXiv, Semantic Scholar, and OpenAlex with transparent fit and difficulty explanations.",
    tag: "IN PAPER",
  },
  {
    step: "03",
    title: "Evidence-Grounded Blueprint",
    description:
      "Turn a selected paper into modules, milestones, and evaluations with paper facts separated from adaptations.",
    tag: "INFERRED",
  },
];

export default function HomePage() {
  return (
    <div className="space-y-12">
      <section className="brutal-card p-6 sm:p-10">
        <div className="max-w-3xl space-y-6">
          <div className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2.5 py-1 font-mono text-xs font-bold uppercase tracking-wider">
            CS / IT Undergraduate Edition
          </div>
          <h1 className="text-4xl font-bold leading-tight sm:text-5xl">
            Find research you can actually build.
          </h1>
          <p className="max-w-[68ch] text-base text-[var(--muted-ink)] sm:text-lg">
            Research-to-Project matches your current skills and constraints to real scholarly
            papers, explains why each paper fits, and translates a chosen paper into a practical,
            source-grounded prototype plan.
          </p>
          <div className="flex flex-wrap gap-4 pt-2">
            <Link href="/discover" className="brutal-btn brutal-btn-primary">
              Start Discovery
            </Link>
            <Link href="/onboarding/profile" className="brutal-btn brutal-btn-secondary">
              Build Student Profile
            </Link>
          </div>
        </div>
      </section>

      <section aria-labelledby="how-it-works" className="space-y-4">
        <h2 id="how-it-works" className="font-mono text-sm font-bold uppercase tracking-wider">
          Core Workflow
        </h2>
        <div className="grid gap-6 md:grid-cols-3">
          {WORKFLOW_STEPS.map((item) => (
            <article key={item.step} className="brutal-panel p-6 flex flex-col justify-between gap-4">
              <div className="space-y-3">
                <div className="flex items-center justify-between">
                  <span className="font-mono text-xs font-bold text-[var(--muted-ink)]">
                    STEP {item.step}
                  </span>
                  <span className="border-2 border-[var(--ink)] bg-[var(--paper)] px-2 py-0.5 font-mono text-[11px] font-semibold uppercase">
                    {item.tag}
                  </span>
                </div>
                <h3 className="text-xl font-bold">{item.title}</h3>
                <p className="text-sm text-[var(--muted-ink)]">{item.description}</p>
              </div>
            </article>
          ))}
        </div>
      </section>
    </div>
  );
}
