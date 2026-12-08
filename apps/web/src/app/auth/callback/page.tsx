"use client";

import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { meApi } from "@/lib/api";
import { getSupabaseBrowserClient } from "@/lib/supabase";

export default function AuthCallbackPage() {
  const router = useRouter();
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let active = true;
    async function finishAuth() {
      const supabase = getSupabaseBrowserClient();
      if (!supabase) {
        if (active) setError("Supabase Auth is not configured.");
        return;
      }

      const params = new URLSearchParams(window.location.search);
      const code = params.get("code");
      if (code) {
        const { error: exchangeError } =
          await supabase.auth.exchangeCodeForSession(code);
        if (exchangeError) {
          if (active) setError(exchangeError.message);
          return;
        }
      }

      try {
        const me = await meApi.getMe();
        if (!active) return;
        router.replace(me.onboarding_complete ? "/dashboard" : "/onboarding/profile");
      } catch {
        if (active) router.replace("/onboarding/profile");
      }
    }

    void finishAuth();
    return () => {
      active = false;
    };
  }, [router]);

  return (
    <div className="mx-auto max-w-md">
      <div className="brutal-card p-6 space-y-3">
        <h1 className="text-xl font-bold">Completing Google Sign-In...</h1>
        {error ? (
          <div className="border-2 border-[var(--ink)] bg-[var(--coral)] p-3 text-sm">
            {error}
          </div>
        ) : (
          <p className="font-mono text-xs uppercase text-[var(--muted-ink)]">
            Verifying session and checking your student profile...
          </p>
        )}
      </div>
    </div>
  );
}
