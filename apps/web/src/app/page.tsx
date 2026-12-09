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
      "Retrieve real records from arXiv, Semantic Scholar, and OpenAlex with readiness tiers and vocabulary primers.",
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
    <div className="space-y-10">
      <section className="border-2 border-[var(--ink)] bg-[#5B3BFF] p-6 sm:p-10 shadow-[6px_6px_0_#171717]">
        <div className="grid gap-8 lg:grid-cols-[1.2fr_0.8fr] lg:items-center">
          <div className="space-y-6">
            <div className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-3 py-1 font-mono text-xs font-bold uppercase tracking-wider text-[var(--ink)]">
              CS / IT Undergraduate Edition
            </div>
            <h1 className="text-4xl font-extrabold uppercase leading-[1.05] tracking-tight sm:text-6xl">
              <span className="inline-block bg-[var(--surface)] px-3 py-1 border-2 border-[var(--ink)] shadow-[4px_4px_0_#171717]">
                Find Research
              </span>
              <br />
              <span className="mt-2 inline-block bg-[var(--acid)] px-3 py-1 border-2 border-[var(--ink)] shadow-[4px_4px_0_#171717]">
                You Can Build.
              </span>
            </h1>
            <p className="max-w-[60ch] text-base font-medium text-[var(--surface)] sm:text-lg">
              Matched to your academic year and skills. Protected from impossible theory papers.
              Translated into an evidence-grounded prototype blueprint.
            </p>
            <div className="flex flex-wrap gap-4 pt-2">
              <Link href="/discover" className="brutal-btn brutal-btn-primary">
                Start Discovery →
              </Link>
              <Link href="/onboarding/profile" className="brutal-btn brutal-btn-secondary">
                Build Student Profile →
              </Link>
            </div>
          </div>

          <div className="border-2 border-[var(--ink)] bg-[var(--surface)] shadow-[6px_6px_0_#171717]">
            <div className="flex items-center justify-between border-b-2 border-[var(--ink)] bg-[var(--ink)] px-3 py-2 text-[var(--surface)] font-mono text-xs font-bold uppercase">
              <span>○ □ ✕ // SYSTEM OVERVIEW</span>
              <span>LIVE</span>
            </div>
            <div className="p-5 space-y-4">
              <div className="grid grid-cols-3 gap-3 text-center">
                <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-3">
                  <p className="font-mono text-2xl font-extrabold">3</p>
                  <p className="font-mono text-[10px] font-bold uppercase text-[var(--muted-ink)]">
                    Scholarly APIs
                  </p>
                </div>
                <div className="border-2 border-[var(--ink)] bg-[var(--acid)] p-3">
                  <p className="font-mono text-2xl font-extrabold">≤ 6</p>
                  <p className="font-mono text-[10px] font-bold uppercase">
                    Ranked Papers
                  </p>
                </div>
                <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-3">
                  <p className="font-mono text-2xl font-extrabold">100%</p>
                  <p className="font-mono text-[10px] font-bold uppercase text-[var(--muted-ink)]">
                    Source-Cited
                  </p>
                </div>
              </div>
              <div className="border-2 border-[var(--ink)] bg-[var(--paper)] p-3 font-mono text-xs space-y-1">
                <p className="font-bold uppercase">Readiness Guardrail Active</p>
                <p className="text-[var(--muted-ink)]">
                  Detects 3–4 yr theory prerequisites &amp; surfaces beginner vocabulary primers.
                </p>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section aria-labelledby="how-it-works" className="space-y-4">
        <h2 id="how-it-works" className="font-mono text-sm font-bold uppercase tracking-wider">
          Core Workflow
        </h2>
        <div className="grid gap-6 md:grid-cols-3">
          {WORKFLOW_STEPS.map((item) => (
            <article
              key={item.step}
              className="border-2 border-[var(--ink)] bg-[var(--surface)] shadow-[4px_4px_0_#171717] flex flex-col justify-between"
            >
              <div className="flex items-center justify-between border-b-2 border-[var(--ink)] bg-[var(--paper)] px-4 py-2 font-mono text-xs font-bold uppercase">
                <span>STEP {item.step}</span>
                <span className="border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5 text-[10px]">
                  {item.tag}
                </span>
              </div>
              <div className="p-5 space-y-2">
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
