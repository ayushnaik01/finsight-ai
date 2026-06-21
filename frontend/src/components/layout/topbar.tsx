"use client";

import { LogOut, Menu } from "lucide-react";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { Logo } from "@/components/brand/logo";
import { createClient } from "@/lib/supabase/client";

export function Topbar({ userEmail, onMenu }: { userEmail?: string | null; onMenu: () => void }) {
  const router = useRouter();
  const [signingOut, setSigningOut] = useState(false);

  async function signOut() {
    setSigningOut(true);
    try {
      await createClient().auth.signOut();
    } catch {
      /* ignore */
    }
    router.push("/login");
    router.refresh();
  }

  const initial = (userEmail || "?").charAt(0).toUpperCase();

  return (
    <header className="sticky top-0 z-20 flex h-14 items-center justify-between gap-3 border-b border-border bg-background/80 px-4 backdrop-blur sm:px-6">
      <div className="flex items-center gap-3">
        <button
          onClick={onMenu}
          className="text-muted hover:text-foreground lg:hidden"
          aria-label="Open menu"
        >
          <Menu className="size-5" />
        </button>
        <div className="lg:hidden">
          <Logo showText={false} />
        </div>
        <span className="hidden text-sm text-muted lg:block">Investment Research Terminal</span>
      </div>

      <div className="flex items-center gap-3">
        {userEmail && <span className="hidden text-xs text-muted sm:block">{userEmail}</span>}
        <div className="flex size-7 items-center justify-center rounded-full border border-border bg-surface-2 text-xs font-medium text-positive">
          {initial}
        </div>
        <button
          onClick={signOut}
          disabled={signingOut}
          className="flex items-center gap-1.5 rounded-md px-2 py-1.5 text-xs text-muted transition-colors hover:bg-surface-2 hover:text-foreground disabled:opacity-50"
        >
          <LogOut className="size-4" />
          <span className="hidden sm:inline">Sign out</span>
        </button>
      </div>
    </header>
  );
}
