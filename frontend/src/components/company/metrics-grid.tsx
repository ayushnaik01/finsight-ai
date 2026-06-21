import { fmtCompact, fmtNumber, fmtPercent } from "@/lib/format";
import type { CompanyResponse } from "@/lib/types";
import { MetricCard } from "./metric-card";

export function MetricsGrid({ company }: { company: CompanyResponse }) {
  const m = company.metrics;
  const c = company.currency;

  const growthAccent =
    m.revenue_growth == null ? "default" : m.revenue_growth >= 0 ? "positive" : "negative";

  const items = [
    { label: "Market Cap", value: fmtCompact(m.market_cap, c) },
    { label: "Revenue (TTM)", value: fmtCompact(m.revenue, c) },
    { label: "Net Profit (TTM)", value: fmtCompact(m.net_income, c) },
    { label: "Total Debt", value: fmtCompact(m.total_debt, c) },
    { label: "P/E Ratio", value: fmtNumber(m.pe_ratio) },
    { label: "P/B Ratio", value: fmtNumber(m.pb_ratio) },
    { label: "ROE", value: fmtPercent(m.roe) },
    { label: "ROCE", value: fmtPercent(m.roce) },
    { label: "EPS", value: fmtNumber(m.eps) },
    { label: "Dividend Yield", value: fmtPercent(m.dividend_yield) },
    { label: "Debt / Equity", value: fmtNumber(m.debt_to_equity) },
    {
      label: "Revenue Growth",
      value: fmtPercent(m.revenue_growth),
      accent: growthAccent as "default" | "positive" | "negative",
    },
  ];

  return (
    <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
      {items.map((it) => (
        <MetricCard key={it.label} label={it.label} value={it.value} accent={it.accent} />
      ))}
    </div>
  );
}
