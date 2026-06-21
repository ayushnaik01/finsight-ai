"use client";

import { ArrowLeft, Clock, GitCompareArrows, Scale, Sparkles, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { CompanyHeader } from "@/components/company/company-header";
import { CompareView } from "@/components/compare/compare-view";
import { MetricsGrid } from "@/components/company/metrics-grid";
import { DiffView } from "@/components/diff/diff-view";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { ThesisView } from "@/components/research/thesis-view";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { api } from "@/lib/api";
import { fmtDateTime } from "@/lib/format";
import type {
  CompareResponse,
  DiffResponse,
  ResearchResponse,
  SavedComparisonItem,
  SavedDiffItem,
  SavedResearchItem,
} from "@/lib/types";

type Tab = "research" | "compare" | "diff";
type Detail =
  | { type: "research"; data: ResearchResponse }
  | { type: "compare"; data: CompareResponse }
  | { type: "diff"; data: DiffResponse }
  | null;

const TABS: { key: Tab; label: string; icon: typeof Sparkles }[] = [
  { key: "research", label: "Research", icon: Sparkles },
  { key: "compare", label: "Comparisons", icon: Scale },
  { key: "diff", label: "Diffs", icon: GitCompareArrows },
];

function HistoryRow({
  title,
  subtitle,
  badge,
  onOpen,
  onDelete,
}: {
  title: string;
  subtitle: string;
  badge?: React.ReactNode;
  onOpen: () => void;
  onDelete: () => void;
}) {
  return (
    <Card className="flex items-center justify-between gap-3 p-4">
      <button onClick={onOpen} className="flex min-w-0 flex-1 items-center gap-3 text-left">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <p className="truncate text-sm font-medium">{title}</p>
            {badge}
          </div>
          <p className="mt-0.5 text-xs text-muted">{subtitle}</p>
        </div>
      </button>
      <Button size="icon" variant="ghost" onClick={onDelete} aria-label="Delete">
        <Trash2 className="size-4" />
      </Button>
    </Card>
  );
}

export default function HistoryClient() {
  const [tab, setTab] = useState<Tab>("research");
  const [research, setResearch] = useState<SavedResearchItem[] | null>(null);
  const [comparisons, setComparisons] = useState<SavedComparisonItem[] | null>(null);
  const [diffs, setDiffs] = useState<SavedDiffItem[] | null>(null);
  const [detail, setDetail] = useState<Detail>(null);
  const [loadingDetail, setLoadingDetail] = useState(false);

  useEffect(() => {
    api.listResearch().then(setResearch).catch(() => setResearch([]));
    api.listComparisons().then(setComparisons).catch(() => setComparisons([]));
    api.listDiffs().then(setDiffs).catch(() => setDiffs([]));
  }, []);

  async function open(fn: () => Promise<Detail>) {
    setLoadingDetail(true);
    try {
      setDetail(await fn());
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load report.");
    } finally {
      setLoadingDetail(false);
    }
  }

  if (loadingDetail) {
    return (
      <div className="flex items-center gap-2 text-sm text-muted">
        <Spinner /> Loading report…
      </div>
    );
  }

  if (detail) {
    return (
      <div>
        <Button variant="ghost" size="sm" className="no-print mb-4" onClick={() => setDetail(null)}>
          <ArrowLeft className="size-4" /> Back to history
        </Button>
        {detail.type === "research" && (
          <div className="space-y-5">
            <Card className="print-surface">
              <CardContent className="p-5">
                <CompanyHeader company={detail.data.company} />
              </CardContent>
            </Card>
            <MetricsGrid company={detail.data.company} />
            <ThesisView data={detail.data} />
          </div>
        )}
        {detail.type === "compare" && <CompareView data={detail.data} />}
        {detail.type === "diff" && <DiffView data={detail.data} />}
      </div>
    );
  }

  const active = TABS.find((t) => t.key === tab)!;

  return (
    <div>
      <PageHeader title="History" description="Your saved research notes, comparisons, and diffs." />

      <div className="mb-5 inline-flex rounded-lg border border-border bg-surface p-1">
        {TABS.map((t) => {
          const Icon = t.icon;
          return (
            <button
              key={t.key}
              onClick={() => setTab(t.key)}
              className={`flex items-center gap-2 rounded-md px-3 py-1.5 text-sm transition-colors ${
                tab === t.key ? "bg-surface-2 text-foreground" : "text-muted hover:text-foreground"
              }`}
            >
              <Icon className="size-4" />
              {t.label}
            </button>
          );
        })}
      </div>

      <div className="space-y-3">
        {tab === "research" && research === null && <Skeleton className="h-16" />}
        {tab === "research" &&
          research?.map((r) => (
            <HistoryRow
              key={r.id}
              title={r.company_name || r.ticker}
              subtitle={`${r.ticker} · ${fmtDateTime(r.created_at)}`}
              badge={r.stance ? <Badge variant="outline">{r.stance}</Badge> : undefined}
              onOpen={() => open(async () => ({ type: "research", data: await api.getResearch(r.id) }))}
              onDelete={async () => {
                await api.deleteResearch(r.id);
                setResearch((p) => (p || []).filter((x) => x.id !== r.id));
                toast("Deleted");
              }}
            />
          ))}

        {tab === "compare" && comparisons === null && <Skeleton className="h-16" />}
        {tab === "compare" &&
          comparisons?.map((c) => (
            <HistoryRow
              key={c.id}
              title={`${c.ticker_a} vs ${c.ticker_b}`}
              subtitle={fmtDateTime(c.created_at)}
              onOpen={() => open(async () => ({ type: "compare", data: await api.getComparison(c.id) }))}
              onDelete={async () => {
                await api.deleteComparison(c.id);
                setComparisons((p) => (p || []).filter((x) => x.id !== c.id));
                toast("Deleted");
              }}
            />
          ))}

        {tab === "diff" && diffs === null && <Skeleton className="h-16" />}
        {tab === "diff" &&
          diffs?.map((d) => (
            <HistoryRow
              key={d.id}
              title={`${d.label_a || "A"} → ${d.label_b || "B"}`}
              subtitle={fmtDateTime(d.created_at)}
              onOpen={() => open(async () => ({ type: "diff", data: await api.getDiff(d.id) }))}
              onDelete={async () => {
                await api.deleteDiff(d.id);
                setDiffs((p) => (p || []).filter((x) => x.id !== d.id));
                toast("Deleted");
              }}
            />
          ))}

        {tab === "research" && research?.length === 0 && (
          <EmptyState icon={Clock} title="No saved research yet" description="Generate a thesis on the Research page; it's saved here automatically." />
        )}
        {tab === "compare" && comparisons?.length === 0 && (
          <EmptyState icon={Clock} title="No saved comparisons yet" description="Run a comparison on the Compare page." />
        )}
        {tab === "diff" && diffs?.length === 0 && (
          <EmptyState icon={Clock} title="No saved diffs yet" description="Run a research diff on the Research Diff page." />
        )}
      </div>

      <p className="mt-6 text-xs text-faint">Viewing {active.label.toLowerCase()} history.</p>
    </div>
  );
}
