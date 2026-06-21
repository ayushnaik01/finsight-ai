"use client";

import { Search } from "lucide-react";
import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Spinner } from "@/components/ui/spinner";

export const EXAMPLE_TICKERS = ["RELIANCE", "TCS", "INFY", "HDFCBANK", "ICICIBANK"];

export function TickerSearch({
  initial = "",
  onSearch,
  loading = false,
  placeholder = "Enter a ticker — e.g. RELIANCE, INFY, AAPL",
  cta = "Search",
}: {
  initial?: string;
  onSearch: (ticker: string) => void;
  loading?: boolean;
  placeholder?: string;
  cta?: string;
}) {
  const [value, setValue] = useState(initial);

  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const t = value.trim().toUpperCase();
        if (t) onSearch(t);
      }}
      className="flex w-full gap-2"
    >
      <Input
        value={value}
        onChange={(e) => setValue(e.target.value)}
        placeholder={placeholder}
        className="flex-1"
        autoCapitalize="characters"
        spellCheck={false}
      />
      <Button type="submit" disabled={loading} className="shrink-0">
        {loading ? <Spinner /> : <Search className="size-4" />}
        <span className="hidden sm:inline">{cta}</span>
      </Button>
    </form>
  );
}
