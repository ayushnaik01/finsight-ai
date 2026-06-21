import { FileText, GitCompareArrows, Sparkles } from "lucide-react";
import { Suspense } from "react";
import { LoginForm } from "@/components/auth/login-form";
import { Logo } from "@/components/brand/logo";

export const metadata = { title: "Sign in — FinSight AI" };

export default function LoginPage() {
  return (
    <div className="grid min-h-screen lg:grid-cols-2">
      {/* Brand panel */}
      <div className="relative hidden flex-col justify-between border-r border-border bg-surface p-10 lg:flex">
        <Logo />
        <div className="space-y-6">
          <h1 className="text-3xl font-semibold leading-tight tracking-tight">
            Understand any company
            <br />
            in minutes, not hours.
          </h1>
          <p className="max-w-md text-muted">
            Live fundamentals, AI investment theses, document intelligence, and a year-over-year
            research diff engine — all in one terminal.
          </p>
          <ul className="space-y-3 text-sm text-foreground/90">
            <li className="flex items-center gap-3">
              <Sparkles className="size-4 text-positive" /> Institutional-style AI research notes
            </li>
            <li className="flex items-center gap-3">
              <FileText className="size-4 text-positive" /> Chat with annual reports &amp; transcripts
            </li>
            <li className="flex items-center gap-3">
              <GitCompareArrows className="size-4 text-positive" /> FY-over-FY research diff engine
            </li>
          </ul>
        </div>
        <p className="text-xs text-faint">Educational research tool — not investment advice.</p>
      </div>

      {/* Form panel */}
      <div className="flex items-center justify-center p-6">
        <div className="w-full max-w-sm">
          <div className="mb-8 lg:hidden">
            <Logo />
          </div>
          <Suspense fallback={<div className="h-72" />}>
            <LoginForm />
          </Suspense>
        </div>
      </div>
    </div>
  );
}
