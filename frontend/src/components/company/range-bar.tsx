import { fmtPrice } from "@/lib/format";

export function RangeBar({
  low,
  high,
  current,
  currency,
}: {
  low: number | null;
  high: number | null;
  current: number | null;
  currency: string | null;
}) {
  if (low == null || high == null || current == null || high <= low) return null;
  const pct = Math.min(100, Math.max(0, ((current - low) / (high - low)) * 100));

  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <p className="label-caps mb-3">52-Week Range</p>
      <div className="relative h-1.5 rounded-full bg-surface-2">
        <div
          className="absolute inset-y-0 left-0 rounded-full bg-positive/30"
          style={{ width: `${pct}%` }}
        />
        <div
          className="absolute top-1/2 size-3 -translate-x-1/2 -translate-y-1/2 rounded-full bg-foreground ring-2 ring-background"
          style={{ left: `${pct}%` }}
          title={fmtPrice(current, currency)}
        />
      </div>
      <div className="mt-2 flex justify-between text-xs text-muted">
        <span className="text-numeric">{fmtPrice(low, currency)}</span>
        <span className="text-numeric text-foreground">{fmtPrice(current, currency)}</span>
        <span className="text-numeric">{fmtPrice(high, currency)}</span>
      </div>
    </div>
  );
}
