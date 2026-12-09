"use client";

import Link from "next/link";
import { useEffect, useState, type ReactNode } from "react";
import { getSupabaseBrowserClient } from "@/lib/supabase";

const NAV_ITEMS = [
  { href: "/discover", num: "01", label: "Discover" },
  { href: "/dashboard", num: "02", label: "Saved" },
  { href: "/projects", num: "03", label: "Projects" },
  { href: "/settings/profile", num: "04", label: "Profile" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const [userEmail, setUserEmail] = useState<string | null>(null);

  useEffect(() => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase) return;

    supabase.auth.getSession().then(({ data }) => {
      setUserEmail(data.session?.user?.email ?? null);
    });

    const { data: sub } = supabase.auth.onAuthStateChange((_event, session) => {
      setUserEmail(session?.user?.email ?? null);
    });

    return () => {
      sub.subscription.unsubscribe();
    };
  }, []);

  async function handleSignOut() {
    const supabase = getSupabaseBrowserClient();
    if (supabase) {
      await supabase.auth.signOut();
    }
    window.location.href = "/auth/sign-in";
  }
  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)] text-[var(--ink)]">
      <header className="border-b-2 border-[var(--ink)] bg-[var(--ink)] text-[var(--surface)]">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link
            href="/"
            className="flex items-center gap-3 font-mono text-sm font-bold uppercase tracking-wider text-[var(--surface)]"
          >
            <span className="inline-block border-2 border-[var(--acid)] bg-[var(--acid)] px-2 py-0.5 text-[var(--ink)]">
              R2P
            </span>
            <span>Research-to-Project</span>
          </Link>

          <nav aria-label="Primary navigation" className="flex flex-wrap items-center gap-2">
            {NAV_ITEMS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                className="border-2 border-transparent px-3 py-1.5 font-mono text-xs font-semibold uppercase tracking-wider text-[var(--surface)] hover:border-[var(--acid)] hover:text-[var(--acid)]"
              >
                <span className="mr-1.5 text-[var(--acid)]">{item.num}</span>
                {item.label}
              </Link>
            ))}
            {userEmail ? (
              <button
                type="button"
                onClick={() => void handleSignOut()}
                className="border-2 border-[var(--acid)] bg-[var(--acid)] px-3 py-1 font-mono text-xs font-bold uppercase text-[var(--ink)]"
                title={userEmail}
              >
                Sign Out
              </button>
            ) : (
              <Link
                href="/auth/sign-in"
                className="border-2 border-transparent px-3 py-1.5 font-mono text-xs font-semibold uppercase tracking-wider text-[var(--surface)] hover:border-[var(--acid)] hover:text-[var(--acid)]"
              >
                <span className="mr-1.5 text-[var(--acid)]">05</span>
                Sign In
              </Link>
            )}
          </nav>
        </div>
      </header>

      <div className="border-b-2 border-[var(--ink)] bg-[var(--acid)] py-1.5 overflow-hidden">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-center gap-x-6 gap-y-1 px-4 font-mono text-[11px] font-bold uppercase tracking-widest text-[var(--ink)]">
          <span>• REAL SCHOLARLY METADATA</span>
          <span>• LEVEL-AWARE READINESS</span>
          <span>• RESEARCH VOCABULARY PRIMER</span>
          <span>• EVIDENCE-GROUNDED BLUEPRINTS</span>
        </div>
      </div>

      <main className="mx-auto w-full max-w-[1440px] flex-1 px-4 py-8 sm:px-6">
        {children}
      </main>

      <footer className="border-t-2 border-[var(--ink)] bg-[var(--surface)] py-4 text-xs text-[var(--muted-ink)]">
        <div className="mx-auto flex max-w-[1440px] flex-wrap items-center justify-between gap-2 px-4 sm:px-6 font-mono">
          <span>RESEARCH-TO-PROJECT // EVIDENCE-GROUNDED PROTOTYPE PLANNING</span>
          <span>PHASE 0 FOUNDATION</span>
        </div>
      </footer>
    </div>
  );
}
