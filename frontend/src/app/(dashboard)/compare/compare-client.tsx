"use client";

import { Download, Scale } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CompareView } from "@/components/compare/compare-view";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { api, ApiError } from "@/lib/api";
import type { CompareResponse } from "@/lib/types";

const PAIRS: [string, string][] = [
  ["HDFCBANK", "ICICIBANK"],
  ["TCS", "INFY"],
  ["RELIANCE", "TCS"],
];

export default function CompareClient() {
  const params = useSearchParams();
  const [a, setA] = useState("");
  const [b, setB] = useState("");
  const [result, setResult] = useState<CompareResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async (ta: string, tb: string) => {
    setA(ta);
    setB(tb);
    setLoading(true);
    setError(null);
    try {
      setResult(await api.compare(ta, tb));
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Comparison failed.";
      setError(msg);
      setResult(null);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const qa = params.get("a");
    const qb = params.get("b");
    if (qa && qb) run(qa.toUpperCase(), qb.toUpperCase());
  }, [params, run]);

  return (
    <div>
      <PageHeader
        title="Compare"
        description="Head-to-head comparison of two companies, with an AI-generated summary and verdict."
      >
        {result && (
          <Button variant="secondary" size="sm" onClick={() => window.print()}>
            <Download className="size-4" /> Export PDF
          </Button>
        )}
      </PageHeader>

      <form
        onSubmit={(e) => {
          e.preventDefault();
          const ta = a.trim().toUpperCase();
          const tb = b.trim().toUpperCase();
          if (ta && tb) run(ta, tb);
          else toast.error("Enter two tickers to compare.");
        }}
        className="no-print mb-6 flex flex-col gap-2 sm:flex-row sm:items-center"
      >
        <Input
          value={a}
          onChange={(e) => setA(e.target.value)}
          placeholder="Company A — e.g. HDFCBANK"
          className="sm:flex-1"
          spellCheck={false}
        />
        <span className="text-center text-xs text-faint sm:px-1">vs</span>
        <Input
          value={b}
          onChange={(e) => setB(e.target.value)}
          placeholder="Company B — e.g. ICICIBANK"
          className="sm:flex-1"
          spellCheck={false}
        />
        <Button type="submit" disabled={loading} className="shrink-0">
          {loading ? <Spinner /> : <Scale className="size-4" />} Compare
        </Button>
      </form>

      {loading && (
        <div className="space-y-5">
          <div className="grid gap-3 sm:grid-cols-2">
            <Skeleton className="h-24" />
            <Skeleton className="h-24" />
          </div>
          <Skeleton className="h-80 w-full" />
        </div>
      )}

      {!loading && result && <CompareView data={result} />}

      {!loading && !result && (
        <EmptyState
          icon={Scale}
          title={error ? "Couldn't run the comparison" : "Compare two companies"}
          description={error ? error : "Enter two tickers above, or pick a popular pairing:"}
        >
          <div className="flex flex-wrap justify-center gap-2">
            {PAIRS.map(([x, y]) => (
              <Button key={`${x}-${y}`} variant="secondary" size="sm" onClick={() => run(x, y)}>
                {x} vs {y}
              </Button>
            ))}
          </div>
        </EmptyState>
      )}
    </div>
  );
}
