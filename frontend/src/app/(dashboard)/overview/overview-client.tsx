"use client";

import { LineChart, Sparkles } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { CompanyPanel } from "@/components/company/company-panel";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { EXAMPLE_TICKERS, TickerSearch } from "@/components/ticker-search";
import { Button } from "@/components/ui/button";
import { Skeleton } from "@/components/ui/skeleton";
import { WatchlistButton } from "@/components/watchlist-button";
import { api, ApiError } from "@/lib/api";
import type { CompanyResponse } from "@/lib/types";

function SnapshotSkeleton() {
  return (
    <div className="space-y-5">
      <Skeleton className="h-28 w-full" />
      <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
        {Array.from({ length: 8 }).map((_, i) => (
          <Skeleton key={i} className="h-20" />
        ))}
      </div>
    </div>
  );
}

export default function OverviewClient() {
  const params = useSearchParams();
  const [ticker, setTicker] = useState("");
  const [company, setCompany] = useState<CompanyResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const run = useCallback(async (t: string) => {
    setTicker(t);
    setLoading(true);
    setError(null);
    try {
      setCompany(await api.getCompany(t));
    } catch (err) {
      const msg = err instanceof ApiError ? err.message : "Failed to load company data.";
      setError(msg);
      setCompany(null);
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
        title="Overview"
        description="Search any listed company for a live fundamentals snapshot."
      />

      <div className="mb-6 max-w-2xl">
        <TickerSearch initial={ticker} onSearch={run} loading={loading} cta="Search" />
      </div>

      {loading && <SnapshotSkeleton />}

      {!loading && company && (
        <CompanyPanel
          company={company}
          headerActions={
            <>
              <WatchlistButton ticker={company.display_ticker} />
              <Link href={`/research?ticker=${encodeURIComponent(company.display_ticker)}`}>
                <Button size="sm">
                  <Sparkles className="size-4" /> Generate AI Thesis
                </Button>
              </Link>
            </>
          }
        />
      )}

      {!loading && !company && (
        <EmptyState
          icon={LineChart}
          title={error ? "Couldn't load that ticker" : "Search a company to begin"}
          description={
            error
              ? `${error} Try an exchange suffix like RELIANCE.NS, or pick an example below.`
              : "Enter an NSE/BSE or global ticker to pull live fundamentals. Try one of these:"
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
