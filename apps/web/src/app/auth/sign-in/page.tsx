"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState, type FormEvent } from "react";
import {
  getSupabaseBrowserClient,
  isSupabaseConfigured,
} from "@/lib/supabase";

type AuthMode = "sign_in" | "sign_up" | "magic_link";

export default function SignInPage() {
  const router = useRouter();
  const [mode, setMode] = useState<AuthMode>("sign_in");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [statusMessage, setStatusMessage] = useState<string | null>(null);
  const [errorMessage, setErrorMessage] = useState<string | null>(null);
  const [loading, setLoading] = useState(false);

  const configured = isSupabaseConfigured();

  useEffect(() => {
    const supabase = getSupabaseBrowserClient();
    if (!supabase) return;
    supabase.auth.getSession().then(({ data }) => {
      if (data.session) {
        router.replace("/dashboard");
      }
    });
  }, [router]);

  async function handleGoogleSignIn() {
    setErrorMessage(null);
    setStatusMessage(null);
    const supabase = getSupabaseBrowserClient();
    if (!supabase) {
      setErrorMessage(
        "Supabase Auth is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.",
      );
      return;
    }
    setLoading(true);
    try {
      const { error } = await supabase.auth.signInWithOAuth({
        provider: "google",
        options: {
          redirectTo: `${window.location.origin}/auth/callback`,
        },
      });
      if (error) throw error;
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Google sign-in failed.",
      );
      setLoading(false);
    }
  }

  async function handleSubmit(e: FormEvent) {
    e.preventDefault();
    setErrorMessage(null);
    setStatusMessage(null);

    const supabase = getSupabaseBrowserClient();
    if (!supabase) {
      setErrorMessage(
        "Supabase Auth is not configured. Set NEXT_PUBLIC_SUPABASE_URL and NEXT_PUBLIC_SUPABASE_ANON_KEY.",
      );
      return;
    }

    setLoading(true);
    try {
      if (mode === "magic_link") {
        const { error } = await supabase.auth.signInWithOtp({
          email,
          options: {
            emailRedirectTo: `${window.location.origin}/onboarding/profile`,
          },
        });
        if (error) throw error;
        setStatusMessage("Check your inbox for the sign-in link.");
      } else if (mode === "sign_up") {
        const { error } = await supabase.auth.signUp({ email, password });
        if (error) throw error;
        setStatusMessage(
          "Account created. Check your email if confirmation is required, or continue to onboarding.",
        );
        router.push("/onboarding/profile");
      } else {
        const { error } = await supabase.auth.signInWithPassword({
          email,
          password,
        });
        if (error) throw error;
        router.push("/onboarding/profile");
      }
    } catch (err) {
      setErrorMessage(
        err instanceof Error ? err.message : "Authentication failed.",
      );
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="mx-auto max-w-lg space-y-6">
      <div className="brutal-card p-6 sm:p-8 space-y-6">
        <div className="space-y-2">
          <span className="inline-block border-2 border-[var(--ink)] bg-[var(--acid)] px-2 py-0.5 font-mono text-xs font-bold uppercase">
            Student Access
          </span>
          <h1 className="text-3xl font-bold">Sign in to Research-to-Project</h1>
          <p className="text-sm text-[var(--muted-ink)]">
            Your profile, saved papers, and project blueprints are private to your account.
          </p>
        </div>

        {!configured && (
          <div
            role="status"
            className="border-2 border-[var(--ink)] bg-[var(--paper)] p-4 text-sm"
          >
            <p className="font-mono text-xs font-bold uppercase text-[var(--warning)]">
              NEEDS CHECK // SUPABASE UNCONFIGURED
            </p>
            <p className="mt-1 text-[var(--muted-ink)]">
              Add <code>NEXT_PUBLIC_SUPABASE_URL</code> and{" "}
              <code>NEXT_PUBLIC_SUPABASE_ANON_KEY</code> to <code>.env.local</code> to enable
              live authentication.
            </p>
          </div>
        )}

        <div className="space-y-3">
          <button
            type="button"
            disabled={loading}
            onClick={() => void handleGoogleSignIn()}
            className="brutal-btn brutal-btn-primary w-full"
          >
            Continue with Google
          </button>
          <p className="text-center font-mono text-[11px] uppercase text-[var(--muted-ink)]">
            — or use email —
          </p>
        </div>

        <div className="flex flex-wrap gap-2" role="tablist" aria-label="Authentication mode">
          {(
            [
              ["sign_in", "Password"],
              ["sign_up", "Create account"],
              ["magic_link", "Magic link"],
            ] as const
          ).map(([key, label]) => (
            <button
              key={key}
              type="button"
              role="tab"
              aria-selected={mode === key}
              onClick={() => {
                setMode(key);
                setErrorMessage(null);
                setStatusMessage(null);
              }}
              className={`border-2 border-[var(--ink)] px-3 py-1.5 font-mono text-xs font-semibold uppercase ${
                mode === key
                  ? "bg-[var(--ink)] text-[var(--surface)]"
                  : "bg-[var(--surface)] text-[var(--ink)]"
              }`}
            >
              {label}
            </button>
          ))}
        </div>

        <form onSubmit={handleSubmit} className="space-y-4">
          <div className="space-y-1.5">
            <label htmlFor="email" className="block font-mono text-xs font-bold uppercase">
              Email address
            </label>
            <input
              id="email"
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="student@university.edu"
              className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
            />
          </div>

          {mode !== "magic_link" && (
            <div className="space-y-1.5">
              <label htmlFor="password" className="block font-mono text-xs font-bold uppercase">
                Password
              </label>
              <input
                id="password"
                type="password"
                required
                minLength={8}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                className="w-full border-2 border-[var(--ink)] bg-[var(--surface)] px-3 py-2 text-sm"
              />
              <p className="text-xs text-[var(--muted-ink)]">Minimum 8 characters.</p>
            </div>
          )}

          {errorMessage && (
            <div
              role="alert"
              className="border-2 border-[var(--ink)] bg-[var(--coral)] px-3 py-2 text-sm font-medium text-[var(--ink)]"
            >
              {errorMessage}
            </div>
          )}

          {statusMessage && (
            <div
              role="status"
              className="border-2 border-[var(--ink)] bg-[var(--acid)] px-3 py-2 text-sm font-medium text-[var(--ink)]"
            >
              {statusMessage}
            </div>
          )}

          <button
            type="submit"
            disabled={loading}
            className="brutal-btn brutal-btn-primary w-full"
          >
            {loading
              ? "Working..."
              : mode === "magic_link"
                ? "Send Magic Link"
                : mode === "sign_up"
                  ? "Create Account"
                  : "Sign In"}
          </button>
        </form>
      </div>
    </div>
  );
}
