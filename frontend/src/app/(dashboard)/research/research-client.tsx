"use client";

import { Download, Sparkles } from "lucide-react";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CompanyHeader } from "@/components/company/company-header";
import { MetricsGrid } from "@/components/company/metrics-grid";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { ThesisView } from "@/components/research/thesis-view";
import { EXAMPLE_TICKERS, TickerSearch } from "@/components/ticker-search";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { WatchlistButton } from "@/components/watchlist-button";
import { api, ApiError } from "@/lib/api";
import type { ResearchResponse } from "@/lib/types";

export default function ResearchClient() {
  const params = useSearchParams();
  const [ticker, setTicker] = useState("");
  const [result, setResult] = useState<ResearchResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async (t: string) => {
    setTicker(t);
    setLoading(true);
    setError(null);
    try {
      setResult(await api.generateResearch(t));
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Failed to generate research.";
      setError(msg);
      setResult(null);
      toast.error(msg);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const t = params.get("ticker");
    if (t) run(t.toUpperCase());
  }, [params, run]);

  return (
    <div>
      <PageHeader
        title="AI Investment Thesis"
        description="Generate an institutional-style research note: bull & bear cases, moat, trends, and an overall view."
      />

      <div className="mb-6 max-w-2xl no-print">
        <TickerSearch initial={ticker} onSearch={run} loading={loading} cta="Generate" />
      </div>

      {loading && (
        <div className="space-y-5">
          <div className="flex items-center gap-2 text-sm text-muted">
            <Sparkles className="size-4 animate-pulse text-positive" />
            Generating institutional research note for {ticker}…
          </div>
          <Skeleton className="h-24 w-full" />
          <Skeleton className="h-40 w-full" />
          <div className="grid gap-5 lg:grid-cols-2">
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
          </div>
        </div>
      )}

      {!loading && result && (
        <div id="research-report" className="space-y-5">
          <Card className="print-surface">
            <CardContent className="p-5">
              <CompanyHeader
                company={result.company}
                actions={
                  <div className="no-print flex items-center gap-2">
                    <WatchlistButton ticker={result.company.display_ticker} />
                    <Button variant="secondary" size="sm" onClick={() => window.print()}>
                      <Download className="size-4" /> Export PDF
                    </Button>
                  </div>
                }
              />
            </CardContent>
          </Card>
          <MetricsGrid company={result.company} />
          <ThesisView data={result} />
        </div>
      )}

      {!loading && !result && (
        <EmptyState
          icon={Sparkles}
          title={error ? "Couldn't generate the thesis" : "Generate an AI research note"}
          description={
            error
              ? error
              : "Enter a ticker to produce a balanced, evidence-grounded investment thesis. Try one of these:"
          }
        >
          <div className="flex flex-wrap justify-center gap-2">
            {EXAMPLE_TICKERS.map((t) => (
              <Button key={t} variant="secondary" size="sm" onClick={() => run(t)}>
                {t}
              </Button>
            ))}
          </div>
        </EmptyState>
      )}
    </div>
  );
}
