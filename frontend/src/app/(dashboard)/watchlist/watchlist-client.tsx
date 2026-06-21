"use client";

import { LineChart, Sparkles, Star, Trash2 } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Skeleton } from "@/components/ui/skeleton";
import { api, ApiError } from "@/lib/api";
import type { WatchlistItem } from "@/lib/types";

export default function WatchlistClient() {
  const [items, setItems] = useState<WatchlistItem[] | null>(null);
  const [ticker, setTicker] = useState("");
  const [adding, setAdding] = useState(false);

  useEffect(() => {
    api
      .listWatchlist()
      .then(setItems)
      .catch((err) => {
        toast.error(err instanceof Error ? err.message : "Failed to load watchlist.");
        setItems([]);
      });
  }, []);

  async function add(e: React.FormEvent) {
    e.preventDefault();
    const t = ticker.trim().toUpperCase();
    if (!t) return;
    setAdding(true);
    try {
      const item = await api.addWatchlist(t);
      setItems((prev) => {
        const rest = (prev || []).filter((i) => i.ticker !== item.ticker);
        return [item, ...rest];
      });
      setTicker("");
      toast.success(`Added ${item.ticker}`);
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Failed to add.");
    } finally {
      setAdding(false);
    }
  }

  async function remove(t: string) {
    try {
      await api.removeWatchlist(t);
      setItems((prev) => (prev || []).filter((i) => i.ticker !== t));
      toast("Removed from watchlist");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Remove failed.");
    }
  }

  return (
    <div>
      <PageHeader title="Watchlist" description="Companies you're tracking. Jump to a snapshot or generate a thesis." />

      <form onSubmit={add} className="mb-6 flex max-w-md gap-2">
        <Input
          value={ticker}
          onChange={(e) => setTicker(e.target.value)}
          placeholder="Add a ticker — e.g. RELIANCE"
          spellCheck={false}
        />
        <Button type="submit" disabled={adding}>
          <Star className="size-4" /> Add
        </Button>
      </form>

      {items === null && (
        <div className="space-y-3">
          <Skeleton className="h-16" />
          <Skeleton className="h-16" />
        </div>
      )}

      {items && items.length === 0 && (
        <EmptyState
          icon={Star}
          title="Your watchlist is empty"
          description="Add a ticker above, or use the Watch button on any company snapshot."
        />
      )}

      <div className="space-y-3">
        {items?.map((item) => (
          <Card key={item.id} className="flex items-center justify-between gap-3 p-4">
            <div className="flex items-center gap-3">
              <div className="flex size-9 items-center justify-center rounded-md bg-surface-2">
                <Star className="size-4 fill-positive text-positive" />
              </div>
              <div>
                <p className="text-sm font-medium">{item.ticker}</p>
                {item.company_name && <p className="text-xs text-muted">{item.company_name}</p>}
              </div>
            </div>
            <div className="flex items-center gap-2">
              <Link href={`/overview?ticker=${encodeURIComponent(item.ticker)}`}>
                <Button size="sm" variant="secondary">
                  <LineChart className="size-4" />
                  <span className="hidden sm:inline">Overview</span>
                </Button>
              </Link>
              <Link href={`/research?ticker=${encodeURIComponent(item.ticker)}`}>
                <Button size="sm" variant="secondary">
                  <Sparkles className="size-4" />
                  <span className="hidden sm:inline">Thesis</span>
                </Button>
              </Link>
              <Button size="icon" variant="ghost" onClick={() => remove(item.ticker)} aria-label="Remove">
                <Trash2 className="size-4" />
              </Button>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
