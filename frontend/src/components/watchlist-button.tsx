"use client";

import { Star } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { api } from "@/lib/api";
import { cn } from "@/lib/utils";

export function WatchlistButton({ ticker }: { ticker: string }) {
  const [inList, setInList] = useState<boolean | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    let active = true;
    api
      .listWatchlist()
      .then((items) => active && setInList(items.some((i) => i.ticker === ticker)))
      .catch(() => active && setInList(false));
    return () => {
      active = false;
    };
  }, [ticker]);

  async function toggle() {
    setBusy(true);
    try {
      if (inList) {
        await api.removeWatchlist(ticker);
        setInList(false);
        toast("Removed from watchlist");
      } else {
        await api.addWatchlist(ticker);
        setInList(true);
        toast.success("Added to watchlist");
      }
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Watchlist update failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <Button variant="secondary" size="sm" onClick={toggle} disabled={busy || inList === null}>
      <Star className={cn("size-4", inList && "fill-positive text-positive")} />
      {inList ? "Watching" : "Watch"}
    </Button>
  );
}
