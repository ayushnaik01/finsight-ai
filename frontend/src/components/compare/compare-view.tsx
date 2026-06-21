import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fmtCompact, fmtDateTime, fmtNumber, fmtPercent, fmtPrice } from "@/lib/format";
import type { CompanyMetrics, CompanyResponse, CompareResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

type RowType = "money" | "price" | "pct" | "num";
type Dir = "higher" | "lower" | "none";

const ROWS: { label: string; key: keyof CompanyMetrics; type: RowType; dir: Dir }[] = [
  { label: "Market Cap", key: "market_cap", type: "money", dir: "none" },
  { label: "Current Price", key: "current_price", type: "price", dir: "none" },
  { label: "Revenue (TTM)", key: "revenue", type: "money", dir: "higher" },
  { label: "Net Profit (TTM)", key: "net_income", type: "money", dir: "higher" },
  { label: "Revenue Growth", key: "revenue_growth", type: "pct", dir: "higher" },
  { label: "Profit Margin", key: "profit_margin", type: "pct", dir: "higher" },
  { label: "ROE", key: "roe", type: "pct", dir: "higher" },
  { label: "ROCE", key: "roce", type: "pct", dir: "higher" },
  { label: "P/E Ratio", key: "pe_ratio", type: "num", dir: "none" },
  { label: "P/B Ratio", key: "pb_ratio", type: "num", dir: "none" },
  { label: "Debt / Equity", key: "debt_to_equity", type: "num", dir: "lower" },
  { label: "Dividend Yield", key: "dividend_yield", type: "pct", dir: "higher" },
];

function fmtCell(type: RowType, v: number | null, cur: string | null) {
  switch (type) {
    case "money":
      return fmtCompact(v, cur);
    case "price":
      return fmtPrice(v, cur);
    case "pct":
      return fmtPercent(v);
    default:
      return fmtNumber(v);
  }
}

function winner(a: number | null, b: number | null, dir: Dir): "a" | "b" | null {
  if (dir === "none" || a == null || b == null || a === b) return null;
  if (dir === "higher") return a > b ? "a" : "b";
  return a < b ? "a" : "b";
}

function CompanyMini({ company }: { company: CompanyResponse }) {
  return (
    <Card className="print-surface">
      <CardContent className="p-4">
        <div className="flex items-center gap-2">
          <h3 className="truncate text-sm font-semibold">{company.name || company.display_ticker}</h3>
          <Badge variant="outline">{company.display_ticker}</Badge>
        </div>
        <p className="mt-1 truncate text-xs text-muted">{company.sector || "—"}</p>
        <p className="text-numeric mt-2 text-xl font-semibold">
          {fmtPrice(company.metrics.current_price, company.currency)}
        </p>
      </CardContent>
    </Card>
  );
}

function Swot({
  name,
  strengths,
  weaknesses,
}: {
  name: string;
  strengths: string[];
  weaknesses: string[];
}) {
  return (
    <Card className="print-surface">
      <CardHeader>
        <CardTitle>{name}</CardTitle>
      </CardHeader>
      <CardContent className="space-y-4">
        <div>
          <p className="label-caps mb-2 text-positive">Strengths</p>
          <ul className="space-y-1.5">
            {strengths.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-muted">
                <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-positive" />
                {s}
              </li>
            ))}
          </ul>
        </div>
        <div>
          <p className="label-caps mb-2 text-negative">Weaknesses</p>
          <ul className="space-y-1.5">
            {weaknesses.map((s, i) => (
              <li key={i} className="flex gap-2 text-sm text-muted">
                <span className="mt-1.5 size-1.5 shrink-0 rounded-full bg-negative" />
                {s}
              </li>
            ))}
          </ul>
        </div>
      </CardContent>
    </Card>
  );
}

export function CompareView({ data }: { data: CompareResponse }) {
  const A = data.company_a;
  const B = data.company_b;
  return (
    <div id="compare-report" className="space-y-5">
      <div className="grid gap-3 sm:grid-cols-2">
        <CompanyMini company={A} />
        <CompanyMini company={B} />
      </div>

      <Card className="print-surface overflow-hidden">
        <CardHeader>
          <CardTitle>Financial Comparison</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <table className="w-full text-sm">
            <thead>
              <tr className="border-b border-border">
                <th className="label-caps px-5 py-2.5 text-left font-normal">Metric</th>
                <th className="px-5 py-2.5 text-right font-medium">{A.display_ticker}</th>
                <th className="px-5 py-2.5 text-right font-medium">{B.display_ticker}</th>
              </tr>
            </thead>
            <tbody>
              {ROWS.map((r) => {
                const a = A.metrics[r.key];
                const b = B.metrics[r.key];
                const w = winner(a, b, r.dir);
                return (
                  <tr key={r.label} className="border-b border-border/60 last:border-0">
                    <td className="px-5 py-2.5 text-muted">{r.label}</td>
                    <td
                      className={cn(
                        "text-numeric px-5 py-2.5 text-right",
                        w === "a" && "font-semibold text-positive",
                      )}
                    >
                      {fmtCell(r.type, a, A.currency)}
                    </td>
                    <td
                      className={cn(
                        "text-numeric px-5 py-2.5 text-right",
                        w === "b" && "font-semibold text-positive",
                      )}
                    >
                      {fmtCell(r.type, b, B.currency)}
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </CardContent>
      </Card>

      <Card className="print-surface">
        <CardHeader>
          <CardTitle>AI Comparison Summary</CardTitle>
        </CardHeader>
        <CardContent className="text-sm leading-relaxed text-muted">{data.insight.summary}</CardContent>
      </Card>

      <div className="grid gap-5 lg:grid-cols-2">
        <Swot
          name={A.display_ticker}
          strengths={data.insight.strengths_a}
          weaknesses={data.insight.weaknesses_a}
        />
        <Swot
          name={B.display_ticker}
          strengths={data.insight.strengths_b}
          weaknesses={data.insight.weaknesses_b}
        />
      </div>

      <Card className="print-surface">
        <CardHeader>
          <CardTitle>Competitive Positioning</CardTitle>
        </CardHeader>
        <CardContent className="text-sm leading-relaxed text-muted">
          {data.insight.competitive_positioning}
        </CardContent>
      </Card>

      <Card className="print-surface border-positive/30">
        <CardHeader>
          <CardTitle>Verdict</CardTitle>
        </CardHeader>
        <CardContent className="text-sm leading-relaxed">{data.insight.verdict}</CardContent>
      </Card>

      <p className="text-xs text-faint">
        Generated {fmtDateTime(data.generated_at)} · {data.model} · Educational research, not
        investment advice.
      </p>
    </div>
  );
}
