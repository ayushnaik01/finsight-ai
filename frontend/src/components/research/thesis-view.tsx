import { TrendingDown, TrendingUp } from "lucide-react";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { fmtDateTime } from "@/lib/format";
import type { InvestmentThesis, ResearchResponse } from "@/lib/types";

function stanceVariant(stance: string): "positive" | "negative" | "warning" | "default" {
  const s = stance.toLowerCase();
  if (s.includes("construct") || s.includes("positive") || s.includes("bull")) return "positive";
  if (s.includes("caut") || s.includes("negativ") || s.includes("bear")) return "negative";
  return "default";
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <Card className="print-surface">
      <CardHeader>
        <CardTitle>{title}</CardTitle>
      </CardHeader>
      <CardContent className="text-sm leading-relaxed text-muted">{children}</CardContent>
    </Card>
  );
}

function PointList({ points, color }: { points: string[]; color: string }) {
  if (!points.length) return <p className="text-sm text-faint">No points provided.</p>;
  return (
    <ul className="space-y-2.5">
      {points.map((p, i) => (
        <li key={i} className="flex gap-2.5 text-sm text-muted">
          <span className={`mt-1.5 size-1.5 shrink-0 rounded-full ${color}`} />
          <span>{p}</span>
        </li>
      ))}
    </ul>
  );
}

export function ThesisView({ data }: { data: ResearchResponse }) {
  const t: InvestmentThesis = data.thesis;
  return (
    <div className="space-y-5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2">
          <span className="text-sm text-muted">Analyst stance</span>
          <Badge variant={stanceVariant(t.stance)}>{t.stance || "Neutral"}</Badge>
        </div>
        <span className="text-xs text-faint">
          Generated {fmtDateTime(data.generated_at)} · {data.model}
        </span>
      </div>

      <Section title="Business Overview">
        <p>{t.business_overview}</p>
      </Section>

      <div className="grid gap-5 lg:grid-cols-2">
        <Card className="print-surface">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingUp className="size-4 text-positive" /> Bull Case
            </CardTitle>
          </CardHeader>
          <CardContent>
            <PointList points={t.bull_case} color="bg-positive" />
          </CardContent>
        </Card>
        <Card className="print-surface">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <TrendingDown className="size-4 text-negative" /> Bear Case
            </CardTitle>
          </CardHeader>
          <CardContent>
            <PointList points={t.bear_case} color="bg-negative" />
          </CardContent>
        </Card>
      </div>

      <Section title="Competitive Position">
        <p>{t.competitive_position}</p>
      </Section>
      <Section title="Key Financial Trends">
        <p>{t.key_financial_trends}</p>
      </Section>
      <Section title="Overall View">
        <p>{t.overall_view}</p>
      </Section>

      <p className="text-xs text-faint">
        This AI-generated note is educational research, not investment advice.
      </p>
    </div>
  );
}
