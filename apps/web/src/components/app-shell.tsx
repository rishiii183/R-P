"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useEffect, useState, type ReactNode } from "react";
import { getSupabaseBrowserClient } from "@/lib/supabase";

const NAV_ITEMS = [
  { href: "/discover", num: "01", label: "Discover" },
  { href: "/dashboard", num: "02", label: "Dashboard" },
  { href: "/projects", num: "03", label: "Projects" },
  { href: "/settings/profile", num: "04", label: "Profile" },
];

export function AppShell({ children }: { children: ReactNode }) {
  const pathname = usePathname();
  const [userEmail, setUserEmail] = useState<string | null>(null);
  const [mobileOpen, setMobileOpen] = useState(false);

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

  function isActive(href: string): boolean {
    if (href === "/dashboard") {
      return pathname === "/dashboard" || pathname.startsWith("/papers");
    }
    return pathname === href || pathname.startsWith(`${href}/`);
  }

  const shortHandle = userEmail ? userEmail.split("@")[0] : null;

  return (
    <div className="min-h-screen flex flex-col bg-[var(--paper)] text-[var(--ink)]">
      <header className="sticky top-0 z-40 border-b-2 border-[var(--ink)] bg-[var(--ink)] text-[var(--surface)]">
        <div className="mx-auto flex max-w-[1440px] items-center justify-between gap-4 px-4 py-3 sm:px-6">
          <Link
            href="/"
            className="flex items-center gap-3 font-mono text-sm font-bold uppercase tracking-wider text-[var(--surface)]"
          >
            <span className="inline-flex h-8 w-10 items-center justify-center border-2 border-[var(--acid)] bg-[var(--acid)] font-extrabold text-[var(--ink)] shadow-[2px_2px_0_#FFFDF7]">
              R2P
            </span>
            <span className="flex flex-col leading-none">
              <span className="text-sm font-extrabold tracking-wider">
                Research-to-Project
              </span>
              <span className="mt-1 text-[10px] font-medium tracking-widest text-[var(--acid)]">
                PAPER → PROTOTYPE
              </span>
            </span>
          </Link>

          <nav
            aria-label="Primary navigation"
            className="hidden md:flex items-center border-2 border-[#3A3A3A] bg-[#1F1F1F] divide-x-2 divide-[#3A3A3A]"
          >
            {NAV_ITEMS.map((item) => {
              const active = isActive(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  aria-current={active ? "page" : undefined}
                  className={`px-4 py-2 font-mono text-xs font-bold uppercase tracking-wider transition-colors ${
                    active
                      ? "bg-[var(--surface)] text-[var(--ink)]"
                      : "text-[var(--surface)] hover:bg-[#2A2A2A] hover:text-[var(--acid)]"
                  }`}
                >
                  <span
                    className={`mr-1.5 ${
                      active ? "text-[#5B3BFF]" : "text-[var(--acid)]"
                    }`}
                  >
                    {item.num}
                  </span>
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="hidden md:flex items-center gap-3">
            {userEmail ? (
              <>
                <Link
                  href="/settings/profile"
                  className="border-2 border-[#3A3A3A] bg-[#1F1F1F] px-3 py-1.5 font-mono text-xs text-[var(--surface)] hover:border-[var(--acid)]"
                  title={userEmail}
                >
                  @{shortHandle}
                </Link>
                <button
                  type="button"
                  onClick={() => void handleSignOut()}
                  className="border-2 border-[var(--ink)] bg-[var(--acid)] px-4 py-1.5 font-mono text-xs font-extrabold uppercase tracking-wider text-[var(--ink)] shadow-[2px_2px_0_#FFFDF7] hover:-translate-x-0.5 hover:-translate-y-0.5 transition-transform cursor-pointer"
                >
                  Sign Out
                </button>
              </>
            ) : (
              <Link
                href="/auth/sign-in"
                className="border-2 border-[var(--ink)] bg-[var(--acid)] px-4 py-1.5 font-mono text-xs font-extrabold uppercase tracking-wider text-[var(--ink)] shadow-[2px_2px_0_#FFFDF7] hover:-translate-x-0.5 hover:-translate-y-0.5 transition-transform"
              >
                Sign In →
              </Link>
            )}
          </div>

          <button
            type="button"
            aria-expanded={mobileOpen}
            aria-label="Toggle navigation menu"
            onClick={() => setMobileOpen((prev) => !prev)}
            className="md:hidden border-2 border-[var(--acid)] bg-[var(--ink)] px-3 py-1.5 font-mono text-xs font-bold uppercase text-[var(--acid)]"
          >
            {mobileOpen ? "Close" : "Menu"}
          </button>
        </div>

        {mobileOpen && (
          <div className="md:hidden border-t-2 border-[#3A3A3A] bg-[#1F1F1F] px-4 py-3 space-y-2">
            {NAV_ITEMS.map((item) => {
              const active = isActive(item.href);
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  className={`block border-2 px-3 py-2 font-mono text-xs font-bold uppercase ${
                    active
                      ? "border-[var(--ink)] bg-[var(--acid)] text-[var(--ink)]"
                      : "border-[#3A3A3A] bg-[var(--ink)] text-[var(--surface)]"
                  }`}
                >
                  <span className="mr-2">{item.num}</span>
                  {item.label}
                </Link>
              );
            })}
            {userEmail ? (
              <button
                type="button"
                onClick={() => void handleSignOut()}
                className="w-full border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 font-mono text-xs font-bold uppercase text-[var(--ink)]"
              >
                Sign Out (@{shortHandle})
              </button>
            ) : (
              <Link
                href="/auth/sign-in"
                onClick={() => setMobileOpen(false)}
                className="block text-center border-2 border-[var(--ink)] bg-[var(--acid)] px-3 py-2 font-mono text-xs font-bold uppercase text-[var(--ink)]"
              >
                Sign In →
              </Link>
            )}
          </div>
        )}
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

      <footer className="border-t-2 border-[var(--ink)] bg-[var(--ink)] text-[var(--surface)]">
        <div className="mx-auto max-w-[1440px] px-4 py-10 sm:px-6">
          <div className="grid gap-8 md:grid-cols-4">
            <div className="space-y-3 md:col-span-2">
              <div className="flex items-center gap-3 font-mono text-sm font-bold uppercase tracking-wider">
                <span className="inline-flex h-8 w-10 items-center justify-center border-2 border-[var(--acid)] bg-[var(--acid)] font-extrabold text-[var(--ink)] shadow-[2px_2px_0_#FFFDF7]">
                  R2P
                </span>
                <span>Research-to-Project</span>
              </div>
              <p className="max-w-md text-xs text-[#C6C4BC] leading-relaxed">
                Find research you can actually build. Real scholarly metadata, level-aware
                readiness checks, research vocabulary primers, and evidence-grounded prototype
                blueprints for CS/IT students.
              </p>
            </div>

            <div className="space-y-2 font-mono text-xs">
              <p className="font-bold uppercase tracking-wider text-[var(--acid)]">Platform</p>
              <ul className="space-y-1.5 text-[#C6C4BC]">
                <li>
                  <Link href="/discover" className="hover:text-[var(--acid)]">
                    01 Discover Papers
                  </Link>
                </li>
                <li>
                  <Link href="/dashboard" className="hover:text-[var(--acid)]">
                    02 Student Dashboard
                  </Link>
                </li>
                <li>
                  <Link href="/projects" className="hover:text-[var(--acid)]">
                    03 Project Blueprints
                  </Link>
                </li>
                <li>
                  <Link href="/settings/profile" className="hover:text-[var(--acid)]">
                    04 Student Profile
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-2 font-mono text-xs">
              <p className="font-bold uppercase tracking-wider text-[var(--acid)]">
                Scholarly Sources
              </p>
              <ul className="space-y-1.5 text-[#C6C4BC]">
                <li>arXiv Atom API</li>
                <li>Semantic Scholar Graph</li>
                <li>OpenAlex Works</li>
                <li className="pt-2">
                  <a
                    href="https://github.com/rishiii183/R-P"
                    target="_blank"
                    rel="noreferrer"
                    className="inline-block border-2 border-[var(--acid)] px-2.5 py-1 font-bold uppercase text-[var(--acid)] hover:bg-[var(--acid)] hover:text-[var(--ink)]"
                  >
                    GitHub Repo →
                  </a>
                </li>
              </ul>
            </div>
          </div>

          <div className="mt-8 flex flex-wrap items-center justify-between gap-2 border-t-2 border-[#3A3A3A] pt-5 font-mono text-[11px] text-[#9E9C94]">
            <span>RESEARCH-TO-PROJECT // EVIDENCE-GROUNDED PROTOTYPE PLANNING</span>
            <span className="text-[var(--acid)]">NO HALLUCINATED PAPERS · SOURCE-CITED</span>
          </div>
        </div>
      </footer>
    </div>
  );
}
