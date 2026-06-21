import { AlertTriangle, ArrowRight, Minus } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fmtDateTime } from "@/lib/format";
import type { DiffResponse } from "@/lib/types";
import { cn } from "@/lib/utils";

function RiskList({ items, tone }: { items: string[]; tone: "new" | "removed" }) {
  if (!items.length) return <p className="text-sm text-faint">None identified.</p>;
  const color = tone === "new" ? "bg-warning" : "bg-positive";
  return (
    <ul className="space-y-2">
      {items.map((r, i) => (
        <li key={i} className="flex gap-2.5 text-sm text-muted">
          <span className={cn("mt-1.5 size-1.5 shrink-0 rounded-full", color)} />
          <span>{r}</span>
        </li>
      ))}
    </ul>
  );
}

function Narrative({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card className="print-surface">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="text-sm leading-relaxed text-muted">{children}</CardContent>
    </Card>
  );
}

export function DiffView({ data }: { data: DiffResponse }) {
  const d = data.diff;
  return (
    <div id="diff-report" className="space-y-5">
      <div className="flex flex-wrap items-center gap-3 text-sm">
        <Badge variant="outline">{data.label_a}</Badge>
        <ArrowRight className="size-4 text-faint" />
        <Badge variant="outline">{data.label_b}</Badge>
      </div>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="print-surface">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <AlertTriangle className="size-4 text-warning" /> New Risks Added
            </CardTitle>
          </CardHeader>
          <CardContent>
            <RiskList items={d.new_risks} tone="new" />
          </CardContent>
        </Card>
        <Card className="print-surface">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Minus className="size-4 text-positive" /> Risks Removed
            </CardTitle>
          </CardHeader>
          <CardContent>
            <RiskList items={d.removed_risks} tone="removed" />
          </CardContent>
        </Card>
      </div>

      <Narrative title="Change in Management Tone">{d.tone_change || "—"}</Narrative>

      <div className="grid gap-5 lg:grid-cols-2">
        <Narrative title="Capital Allocation Changes">{d.capital_allocation_changes || "—"}</Narrative>
        <Narrative title="Debt Changes">{d.debt_changes || "—"}</Narrative>
      </div>

      <Narrative title="Growth Strategy Changes">{d.growth_strategy_changes || "—"}</Narrative>

      <Card className="print-surface border-positive/30">
        <CardHeader>
          <CardTitle>Key Differences Summary</CardTitle>
        </CardHeader>
        <CardContent className="text-sm leading-relaxed">{d.key_differences_summary || "—"}</CardContent>
      </Card>

      <p className="text-xs text-faint">
        Generated {fmtDateTime(data.generated_at)} · {data.model} · Educational research, not
        investment advice.
      </p>
    </div>
  );
}
