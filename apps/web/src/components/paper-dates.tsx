import type { CanonicalPaper } from "@/lib/api";

function formatShortDate(raw: string): string {
  const d = new Date(raw);
  if (Number.isNaN(d.getTime())) return raw;
  return d.toLocaleDateString("en-GB", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export function PaperDateLabels({ paper }: { paper: CanonicalPaper }) {
  const parts: string[] = [];

  if (paper.publisher_publication_date) {
    parts.push(`Published in venue: ${formatShortDate(paper.publisher_publication_date)}`);
  }
  if (paper.first_submitted_at) {
    parts.push(`First submitted: ${formatShortDate(paper.first_submitted_at)}`);
  }
  if (paper.repository_updated_at) {
    parts.push(`Updated: ${formatShortDate(paper.repository_updated_at)}`);
  }
  if (parts.length === 0 && paper.publication_year) {
    parts.push(`Publication date unavailable; year reported as ${paper.publication_year}`);
  }
  if (parts.length === 0) {
    parts.push("Date unavailable in metadata");
  }

  return (
    <div className="flex flex-wrap gap-x-4 gap-y-1 font-mono text-xs text-[var(--muted-ink)]">
      {parts.map((label) => (
        <span key={label}>{label}</span>
      ))}
    </div>
  );
}
