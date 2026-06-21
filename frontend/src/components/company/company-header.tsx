import { Badge } from "@/components/ui/badge";
import { fmtPercent, fmtPrice } from "@/lib/format";
import type { CompanyResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

export function CompanyHeader({
  company,
  actions,
}: {
  company: CompanyResponse;
  actions?: React.ReactNode;
}) {
  const m = company.metrics;
  const change = m.day_change_pct;
  const up = (change ?? 0) >= 0;
  const meta = [company.exchange, company.sector, company.industry].filter(Boolean).join(" · ");

  return (
    <div className="flex flex-col gap-4 sm:flex-row sm:items-start sm:justify-between">
      <div className="space-y-1.5">
        <div className="flex flex-wrap items-center gap-2">
          <h2 className="text-2xl font-semibold tracking-tight">
            {company.name || company.display_ticker}
          </h2>
          <Badge variant="outline">{company.display_ticker}</Badge>
        </div>
        {meta && <p className="text-sm text-muted">{meta}</p>}
        <div className="flex items-baseline gap-3 pt-1">
          <span className="text-numeric text-3xl font-semibold">
            {fmtPrice(m.current_price, company.currency)}
          </span>
          {change != null && (
            <span className={cn("text-sm font-medium", up ? "text-positive" : "text-negative")}>
              {up ? "▲" : "▼"} {fmtPercent(Math.abs(change))}
            </span>
          )}
        </div>
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}
